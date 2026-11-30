from functools import lru_cache

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import generics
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
# swagger: plan views take/return free JSON (fields depend on plan type)
ANY_JSON = extend_schema(request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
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


# ---------- verified user ----------

@ANY_JSON
class MyPlansView(APIView):
    permission_classes = [IsVerified]

    def get(self, request):
        return Response(plans_of(request, {'user': request.user}))


@ANY_JSON
class PlanCreateView(APIView):
    permission_classes = [IsVerified]

    def post(self, request, kind):
        _, serializer_class = get_plan(kind)
        serializer = serializer_class(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=201)


class DocumentCreateView(generics.CreateAPIView):
    permission_classes = [IsVerified]
    serializer_class = DocumentSerializer

    def perform_create(self, serializer):
        plan = get_object_or_404(BankRankCredit, pk=self.kwargs['pk'], user=self.request.user)
        serializer.save(bank_rank_credit=plan)


@ANY_JSON
class MyCreditView(APIView):
    """remaining credit"""
    permission_classes = [IsVerified]

    def get(self, request):
        return Response({'available_credit': available_credit(request.user)})


class MyPaymentsView(generics.ListAPIView):
    """payments with their installments"""
    permission_classes = [IsVerified]
    serializer_class = PaymentSerializer

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user).prefetch_related('installments')


# ---------- admin ----------

@ANY_JSON
class AdminPlansView(APIView):
    """all plans"""
    permission_classes = [IsAdmin]

    def get(self, request):
        user = request.query_params.get('user')
        return Response(plans_of(request, {'user_id': user} if user else {}, admin=True))


@ANY_JSON
class AdminPlanUpdateView(APIView):
    permission_classes = [IsAdmin]

    def patch(self, request, kind, pk):
        model, serializer_class = get_plan(kind, admin=True)
        plan = get_object_or_404(model, pk=pk)
        serializer = serializer_class(plan, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        old, new = plan.status, data.get('status', plan.status)
        if new != old and new not in STEPS[kind].get(old, []):
            raise ValidationError(f'Status cannot change from {old} to {new}.')
        payment = {'start_date': data.pop('start_date', None), 'installment_count': data.pop('installment_count', None)}
        with transaction.atomic():
            plan = serializer.save()
            if new != old and new == CreditStatus.APPROVED:
                try:
                    Payment.objects.create(user=plan.user, total_credit_amount=plan.credit_amount, **payment)
                except DjangoValidationError as exc:
                    raise ValidationError(exc.message_dict)
        return Response(serializer.data)


class AdminPaymentListView(generics.ListAPIView):
    """payments with installments"""
    permission_classes = [IsAdmin]
    serializer_class = PaymentSerializer

    def get_queryset(self):
        user = self.request.query_params.get('user')
        payments = Payment.objects.prefetch_related('installments')
        return payments.filter(user_id=user) if user else payments


class AdminInstallmentListView(generics.ListAPIView):
    """installments, optional"""
    permission_classes = [IsAdmin]
    serializer_class = InstallmentSerializer

    def get_queryset(self):
        user = self.request.query_params.get('user')
        return Installment.objects.filter(payment__user_id=user) if user else Installment.objects.all()


class AdminInstallmentUpdateView(generics.UpdateAPIView):
    permission_classes = [IsAdmin]
    serializer_class = InstallmentSerializer
    queryset = Installment.objects.all()
    http_method_names = ['patch']

    def perform_update(self, serializer):
        payment = serializer.save().payment
        all_paid = not payment.installments.exclude(status=InstallmentStatus.PAID).exists()
        Payment.objects.filter(pk=payment.pk).update(status=PaymentStatus.COMPLETED if all_paid else PaymentStatus.ACTIVE)
