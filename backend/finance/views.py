from functools import lru_cache

from django.core.files.storage import default_storage
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, PolymorphicProxySerializer, extend_schema, inline_serializer
from rest_framework import generics, serializers
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from auth_user.permissions import IsAdmin, IsVerified

from . import notifications
from .models import (
    BankRankCredit, CooperativeCultivationCredit, CreditStatus, Document, Installment, InstallmentStatus,
    InvestmentCredit, Payment, PaymentStatus, ProductCredit, available_credit,
)
from .serializers import DocumentSerializer, InstallmentSerializer, PaymentSerializer, plan_serializer

PLANS = {
    'investment': (InvestmentCredit, ['principal_amount', 'duration_months', 'monthly_profit_percent'],
                   ['investment_start_date']),
    'cooperative': (CooperativeCultivationCredit, ['crop_name', 'land_address', 'land_area', 'harvest_share_percent'], ['agronomist']),
    'product': (ProductCredit, ['crop_name', 'land_address', 'land_area', 'quantity', 'unit'], ['agronomist']),
    'bank': (BankRankCredit, ['bank_rank', 'birth_certificate_image', 'national_id_card_image'], []),
}
# allowed status changes: current status -> next statuses
FIELD_STEPS = {'pending': ['inspected', 'rejected'], 'inspected': ['approved', 'rejected']}
STEPS = {'investment': {'pending': ['approved', 'rejected']}, 'bank': {'pending': ['approved', 'rejected']},
         'cooperative': FIELD_STEPS, 'product': FIELD_STEPS}
BANK_EXTRA = {'documents': DocumentSerializer(many=True, read_only=True), 'credit_report': serializers.JSONField(read_only=True),
              'credit_report_pdf': serializers.FileField(read_only=True)}


def get_plan(kind, admin=False):
    if kind not in PLANS:
        raise NotFound('Unknown plan type.')
    return build_plan(kind, bool(admin))  # one cache key per (kind, admin), however it is called


@lru_cache  # build each serializer class once, not on every request
def build_plan(kind, admin):
    model, user_fields, admin_fields = PLANS[kind]
    extra = BANK_EXTRA if kind == 'bank' else None
    return model, plan_serializer(model, user_fields, admin_fields, admin, extra)


def admin_plans(model):
    """Plans the admin can see: a bank plan only once its credit report (JSON or PDF) is saved."""
    if model is BankRankCredit:
        return model.objects.exclude(credit_report__isnull=True, credit_report_pdf='')
    return model.objects.all()


def plans_of(request, queryset_filter):
    """All plans grouped by type, e.g. {"investment": [...], "bank": [...]}."""
    data = {}
    for kind in PLANS:
        model, serializer = get_plan(kind)
        plans = model.objects.filter(**queryset_filter).order_by('-id')
        if kind == 'bank':
            plans = plans.prefetch_related('documents')
        data[kind] = serializer(plans, many=True, context={'request': request}).data
    return data


def any_plan(name, admin=False):
    return PolymorphicProxySerializer(
        component_name=name, serializers=[get_plan(kind, admin)[1] for kind in PLANS], resource_type_field_name=None,
    )


def plans_by_kind(name):
    return inline_serializer(name, fields={kind: get_plan(kind)[1](many=True) for kind in PLANS})


# ---------- verified user ----------

class MyPlansView(APIView):
    permission_classes = [IsVerified]

    @extend_schema(
        summary='List the signed-in user credit plans, grouped by type.',
        responses={200: plans_by_kind('MyPlans')},
    )
    def get(self, request):
        return Response(plans_of(request, {'user': request.user}))


class PlanCreateThrottle(UserRateThrottle):
    scope = 'plan_create'
    rate = '20/day'  # every new plan sends a paid SMS


class PlanCreateView(APIView):
    permission_classes = [IsVerified]
    throttle_classes = [PlanCreateThrottle]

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
        notifications.plan_registered(request.user, kind)
        return Response(serializer.data, status=201)


def my_pending_plan(model, pk, user):
    """The user's own plan, locked until the transaction ends; only while it is pending.

    Call inside transaction.atomic(). The lock stops an admin decision from
    happening between this check and the save.
    """
    plan = get_object_or_404(model.objects.select_for_update(), pk=pk, user=user)
    if plan.status != CreditStatus.PENDING:
        raise ValidationError('Only a pending plan can be changed.')
    return plan


class PlanUpdateView(APIView):
    """PATCH /plans/<kind>/<id>/: the farmer edits their own plan, only while it is pending."""
    permission_classes = [IsVerified]

    @extend_schema(request=any_plan('Plan'), responses={200: any_plan('Plan')})
    def patch(self, request, kind, pk):
        model, serializer_class = get_plan(kind)
        with transaction.atomic():
            plan = my_pending_plan(model, pk, request.user)
            serializer = serializer_class(plan, data=request.data, partial=True, context={'request': request})
            serializer.is_valid(raise_exception=True)
            serializer.save()
        return Response(serializer.data)


@extend_schema(summary='Attach a collateral document to one of your bank-rank plans.')
class DocumentCreateView(generics.CreateAPIView):
    permission_classes = [IsVerified]
    serializer_class = DocumentSerializer

    def perform_create(self, serializer):
        with transaction.atomic():
            plan = my_pending_plan(BankRankCredit, self.kwargs['pk'], self.request.user)
            serializer.save(bank_rank_credit=plan)


class DocumentDetailView(APIView):
    """PATCH/DELETE /plans/bank/<id>/documents/<doc_id>/: change or remove a document while the plan is pending."""
    permission_classes = [IsVerified]

    def pending_document(self, request, pk, doc_id):
        plan = my_pending_plan(BankRankCredit, pk, request.user)
        return get_object_or_404(Document, pk=doc_id, bank_rank_credit=plan)

    @extend_schema(request=DocumentSerializer, responses={200: DocumentSerializer})
    def patch(self, request, pk, doc_id):
        with transaction.atomic():
            document = self.pending_document(request, pk, doc_id)
            serializer = DocumentSerializer(document, data=request.data, partial=True, context={'request': request})
            serializer.is_valid(raise_exception=True)
            serializer.save()
        return Response(serializer.data)

    @extend_schema(responses={204: None})
    def delete(self, request, pk, doc_id):
        with transaction.atomic():
            self.pending_document(request, pk, doc_id).delete()
        return Response(status=204)


def payments_of(**filters):
    """Payments with their installments and shop purchase"""
    return Payment.objects.filter(**filters).select_related('shop_transaction').prefetch_related('installments')


class MySummaryView(APIView):
    """Everything about money in one place: credit, debt and purchases with installments."""
    permission_classes = [IsVerified]

    @extend_schema(responses={200: inline_serializer('MySummary', fields={
        'available_credit': serializers.DecimalField(max_digits=14, decimal_places=0),
        'remaining_debt': serializers.DecimalField(max_digits=14, decimal_places=0),
        'payments': PaymentSerializer(many=True),
    })})
    def get(self, request):
        payments = PaymentSerializer(payments_of(user=request.user), many=True).data
        return Response({
            'available_credit': available_credit(request.user),
            'remaining_debt': sum(p['remaining'] for p in payments),  # no extra query
            'payments': payments,
        })


# files a user may download: (model, file field, path to the owner)
PRIVATE_FILES = [
    (BankRankCredit, 'birth_certificate_image', 'user'),
    (BankRankCredit, 'national_id_card_image', 'user'),
    (BankRankCredit, 'credit_report_pdf', 'user'),
    (Document, 'file', 'bank_rank_credit__user'),
]


class FinanceFileView(APIView):
    @extend_schema(
        summary='Download a private finance file.',
        description='Access is limited to the owner of the file or an account with `is_admin=True`.',
        responses={
            (200, 'application/pdf', 'image/jpeg', 'image/png', 'application/octet-stream'): OpenApiTypes.BINARY,
            404: OpenApiResponse(description='The file does not exist or is unavailable to this account.'),
        },
    )
    def get(self, request, path):
        name = f'finance/{path}'
        for model, field, owner in PRIVATE_FILES:
            files = model.objects.filter(**{field: name})
            if not request.user.is_admin:
                files = files.filter(**{owner: request.user})
            if files.exists():
                return FileResponse(default_storage.open(name))
        raise Http404


# ---------- admin ----------

class AdminPage(PageNumberPagination):
    """Admin lists come 50 per page: ?page=2 for the next ones."""
    page_size = 50


def user_filter(request, field='user_id'):
    """Optional ?user=<id> filter. A non-number gives 400 instead of a server error."""
    user = request.query_params.get('user')
    if user is None:
        return {}
    if not user.isdigit():
        raise ValidationError({'user': 'Must be a user id (number).'})
    return {field: user}


class AdminPlanPage(PageNumberPagination):
    """Admin plans come 50 per page: ?page=2 for the next ones."""
    page_size = 50


@extend_schema(
    summary='List credit plans of one type, optionally filtered by user id.',
    description='A bank plan shows up only after its credit report is ready.',
    responses={200: any_plan('AdminPlan', admin=True)},
)
class AdminPlanListView(generics.ListAPIView):
    permission_classes = [IsAdmin]
    pagination_class = AdminPlanPage

    def get_serializer_class(self):
        if getattr(self, 'swagger_fake_view', False):  # schema generation: no kind in the URL
            return get_plan('investment', admin=True)[1]
        return get_plan(self.kwargs['kind'], admin=True)[1]

    def get_queryset(self):
        model = get_plan(self.kwargs['kind'], admin=True)[0]  # 404 for an unknown type
        plans = admin_plans(model).filter(**user_filter(self.request)).order_by('-id')
        return plans.prefetch_related('documents') if model is BankRankCredit else plans


class AdminPlanUpdateView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        summary='Update a credit plan status, amount, or review fields.',
        request=any_plan('AdminPlan', admin=True),
        responses={200: any_plan('AdminPlan', admin=True)},
    )
    def patch(self, request, kind, pk):
        model, serializer_class = get_plan(kind, admin=True)
        with transaction.atomic():  # same lock as the farmer's edit
            plan = get_object_or_404(admin_plans(model).select_for_update(), pk=pk)  # 404: not ready for the admin
            serializer = serializer_class(plan, data=request.data, partial=True, context={'request': request})
            serializer.is_valid(raise_exception=True)
            data = serializer.validated_data
            missing_documents = data.pop('missing_documents', [])  # only for the rejection SMS, not stored
            old, new = plan.status, data.get('status', plan.status)
            if new != old and new not in STEPS[kind].get(old, []):
                raise ValidationError(f'Status cannot change from {old} to {new}.')
            if new == CreditStatus.APPROVED and not data.get('credit_amount', plan.credit_amount):
                raise ValidationError('To approve, send credit_amount.')
            serializer.save()
            # credit can't go below what the user has already spent in the shop
            if 'credit_amount' in data and available_credit(plan.user) < 0:
                raise ValidationError({'credit_amount': 'Less than what the user has already spent.'})
            if new != old:  # SMS only on a real decision; sent after the commit
                if new == CreditStatus.APPROVED:
                    notifications.plan_approved(plan.user, kind, plan.credit_amount)
                elif new == CreditStatus.REJECTED:
                    notifications.plan_rejected(plan.user, kind, missing_documents)
        return Response(serializer.data)


@extend_schema(summary='List payments and installments, optionally filtered by user id.')
class AdminPaymentListView(generics.ListAPIView):
    permission_classes = [IsAdmin]
    serializer_class = PaymentSerializer
    pagination_class = AdminPage

    def get_queryset(self):
        return payments_of(**user_filter(self.request)).order_by('-id')


@extend_schema(summary='List installments, optionally filtered by user id.')
class AdminInstallmentListView(generics.ListAPIView):
    permission_classes = [IsAdmin]
    serializer_class = InstallmentSerializer
    pagination_class = AdminPage

    def get_queryset(self):
        return Installment.objects.filter(**user_filter(self.request, 'payment__user_id')).order_by('due_date', 'id')


@extend_schema(summary='Mark an installment paid or unpaid.')
class AdminInstallmentUpdateView(generics.UpdateAPIView):
    permission_classes = [IsAdmin]
    serializer_class = InstallmentSerializer
    queryset = Installment.objects.all()
    http_method_names = ['patch']

    @transaction.atomic
    def perform_update(self, serializer):
        payment_id = serializer.instance.payment_id
        Payment.objects.select_for_update().get(pk=payment_id)  # one update per payment at a time
        serializer.save()
        all_paid = not Installment.objects.filter(payment_id=payment_id).exclude(status=InstallmentStatus.PAID).exists()
        Payment.objects.filter(pk=payment_id).update(status=PaymentStatus.COMPLETED if all_paid else PaymentStatus.ACTIVE)
