from functools import lru_cache

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import PolymorphicProxySerializer, extend_schema, inline_serializer
from rest_framework import generics, serializers
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from auth_user.permissions import IsAdmin, IsVerified

from .models import (
    BankRankCredit, CooperativeCultivationCredit, CreditStatus, Installment, InstallmentStatus,
    InvestmentCredit, Payment, PaymentStatus, ProductCredit, available_credit,
)
from .serializers import DocumentSerializer, InstallmentSerializer, PaymentSerializer, plan_serializer

PLANS = {
    'investment': (InvestmentCredit, ['principal_amount', 'duration_months', 'monthly_profit_percent'], ['investment_start_date']),
    'cooperative': (CooperativeCultivationCredit, ['crop_name', 'land_address', 'land_area', 'harvest_share_percent'], ['agronomist']),
    'product': (ProductCredit, ['crop_name', 'land_address', 'land_area', 'quantity', 'unit'], ['agronomist']),
    'bank': (BankRankCredit, ['bank_rank', 'birth_certificate_image', 'national_id_card_image'], []),
}
# allowed status changes: current status -> next statuses
FIELD_STEPS = {'pending': ['inspected', 'rejected'], 'inspected': ['approved', 'rejected']}
STEPS = {'investment': {'pending': ['approved']}, 'bank': {'pending': ['approved']},
         'cooperative': FIELD_STEPS, 'product': FIELD_STEPS}
BANK_EXTRA = {'documents': DocumentSerializer(many=True, read_only=True)}


@lru_cache  # build each serializer class once, not on every request
def get_plan(kind, admin=False):
    if kind not in PLANS:
        raise NotFound('Unknown plan type.')
    model, user_fields, admin_fields = PLANS[kind]
    extra = BANK_EXTRA if kind == 'bank' else None
    return model, plan_serializer(model, user_fields, admin_fields, admin, extra)


def plans_of(request, queryset_filter, admin=False):
    """All plans grouped by type, e.g. {"investment": [...], "bank": [...]}."""
    data = {}
    for kind in PLANS:
        model, serializer = get_plan(kind, admin)
        plans = model.objects.filter(**queryset_filter)
        if kind == 'bank':
            plans = plans.prefetch_related('documents')  # one query for all documents
        data[kind] = serializer(plans, many=True, context={'request': request}).data
    return data


# Swagger schemas: a plan body is one of the 4 plan serializers
def any_plan(name, admin=False):
    return PolymorphicProxySerializer(
        component_name=name, serializers=[get_plan(kind, admin)[1] for kind in PLANS], resource_type_field_name=None,
    )


def plans_by_kind(name, admin=False):
    return inline_serializer(name, fields={kind: get_plan(kind, admin)[1](many=True) for kind in PLANS})


# ---------- verified user ----------

class MyPlansView(APIView):
    permission_classes = [IsVerified]

    @extend_schema(
        summary='List the signed-in user credit plans, grouped by type.',
        responses={200: plans_by_kind('MyPlans')},
    )
    def get(self, request):
        return Response(plans_of(request, {'user': request.user}))


class PlanCreateView(APIView):
    permission_classes = [IsVerified]

    @extend_schema(
        summary='Submit a credit plan. Kind is investment, cooperative, product, or bank.',
        request=any_plan('Plan'),
        responses={201: any_plan('Plan')},
    )
    def post(self, request, kind):
        _, serializer_class = get_plan(kind)
        serializer = serializer_class(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=201)


@extend_schema(summary='Attach a collateral document to one of your bank-rank plans.')
class DocumentCreateView(generics.CreateAPIView):
    permission_classes = [IsVerified]
    serializer_class = DocumentSerializer

    def perform_create(self, serializer):
        plan = get_object_or_404(BankRankCredit, pk=self.kwargs['pk'], user=self.request.user)
        serializer.save(bank_rank_credit=plan)


class MyCreditView(APIView):
    permission_classes = [IsVerified]

    @extend_schema(
        summary='Return the signed-in user remaining credit.',
        responses={200: inline_serializer('AvailableCredit', fields={
            'available_credit': serializers.DecimalField(max_digits=14, decimal_places=0)})},
    )
    def get(self, request):
        return Response({'available_credit': available_credit(request.user)})


@extend_schema(summary='List the signed-in user payments and their installments.')
class MyPaymentsView(generics.ListAPIView):
    permission_classes = [IsVerified]
    serializer_class = PaymentSerializer

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user).prefetch_related('installments')


# ---------- admin ----------

class AdminPlansView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        summary='List all credit plans, optionally filtered by user id.',
        responses={200: plans_by_kind('AdminPlans', admin=True)},
    )
    def get(self, request):
        user = request.query_params.get('user')
        return Response(plans_of(request, {'user_id': user} if user else {}, admin=True))


class AdminPlanUpdateView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        summary='Update a credit plan status, amount, or review fields.',
        request=any_plan('AdminPlan', admin=True),
        responses={200: any_plan('AdminPlan', admin=True)},
    )
    def patch(self, request, kind, pk):
        model, serializer_class = get_plan(kind, admin=True)
        plan = get_object_or_404(model, pk=pk)
        serializer = serializer_class(plan, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        old, new = plan.status, data.get('status', plan.status)
        if new != old and new not in STEPS[kind].get(old, []):
            raise ValidationError(f'Status cannot change from {old} to {new}.')
        if new == CreditStatus.APPROVED and not data.get('credit_amount', plan.credit_amount):
            raise ValidationError('To approve, send credit_amount.')
        serializer.save()
        return Response(serializer.data)


@extend_schema(summary='List payments and installments, optionally filtered by user id.')
class AdminPaymentListView(generics.ListAPIView):
    permission_classes = [IsAdmin]
    serializer_class = PaymentSerializer

    def get_queryset(self):
        user = self.request.query_params.get('user')
        payments = Payment.objects.prefetch_related('installments')
        return payments.filter(user_id=user) if user else payments


@extend_schema(summary='List installments, optionally filtered by user id.')
class AdminInstallmentListView(generics.ListAPIView):
    permission_classes = [IsAdmin]
    serializer_class = InstallmentSerializer

    def get_queryset(self):
        user = self.request.query_params.get('user')
        return Installment.objects.filter(payment__user_id=user) if user else Installment.objects.all()


@extend_schema(summary='Mark an installment paid or unpaid.')
class AdminInstallmentUpdateView(generics.UpdateAPIView):
    permission_classes = [IsAdmin]
    serializer_class = InstallmentSerializer
    queryset = Installment.objects.all()
    http_method_names = ['patch']

    def perform_update(self, serializer):
        payment = serializer.save().payment
        all_paid = not payment.installments.exclude(status=InstallmentStatus.PAID).exists()
        Payment.objects.filter(pk=payment.pk).update(status=PaymentStatus.COMPLETED if all_paid else PaymentStatus.ACTIVE)
