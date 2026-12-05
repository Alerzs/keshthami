from django.core.files.base import ContentFile
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from auth_user.models import User
from auth_user.permissions import IsVerified
from auth_user.serializers import UserSerializer
from finance.models import BankRankCredit
from finance.views import get_plan, my_pending_plan

from . import finnotech
from .exceptions import CheckFailed
from .identity import check_identity, require_pending_identity
from .models import IdentityProgress
from .serializers import CheckErrorSerializer, CreditReportSerializer, IdentitySerializer


class IdentityThrottle(UserRateThrottle):
    scope = 'identity'  # own counter, separate from the credit report
    rate = '10/day'  # every attempt costs paid Finnotech calls


class CreditReportThrottle(UserRateThrottle):
    scope = 'credit_report'
    rate = '10/day'  # every new report is a paid Finnotech call


class IdentityView(APIView):
    """Verify the account after the Shahkar, identity and address checks pass."""
    throttle_classes = [IdentityThrottle]

    @extend_schema(
        summary='Verify identity with Shahkar, legal name and postal address.',
        description='Retry with the same details to reuse successful checks for up to 24 hours.',
        request=IdentitySerializer,
        responses={
            200: UserSerializer,
            400: OpenApiResponse(
                response=OpenApiTypes.OBJECT,
                description=(
                    'Validation errors are keyed by input field. A failed check returns stage, code and detail. '
                    'Provider check codes: mobile_national_code_mismatch, identity_not_found, '
                    'postal_address_not_found. Account codes: already_verified, national_code_in_use, mobile_changed.'
                ),
            ),
            503: OpenApiResponse(
                response=CheckErrorSerializer,
                description='provider_unavailable at stage shahkar, identity or postal_address.',
            ),
        },
    )
    def post(self, request):
        mobile = request.user.username
        require_pending_identity(request.user, mobile)
        serializer = IdentitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        national_code, postal_code, birth_date = data['national_code'], data['postal_code'], data['birth_date']

        other_users = User.objects.filter(national_code=national_code).exclude(pk=request.user.pk)
        if other_users.exists():
            raise CheckFailed('account', 'national_code_in_use', 'This national code belongs to another account.')
        name, address = check_identity(request.user, national_code, birth_date, postal_code)

        try:
            with transaction.atomic():
                # Wait for an in-flight check before saving the account and clearing progress.
                progress = IdentityProgress.objects.select_for_update().filter(user_id=request.user.pk).first()
                user = User.objects.select_for_update().get(pk=request.user.pk)
                require_pending_identity(user, mobile)
                user.national_code, user.postal_code, user.address = national_code, postal_code, address
                user.first_name, user.last_name = name
                user.birth_date = birth_date.togregorian()
                user.is_verified, user.verified_at = True, timezone.now()
                user.save()
                if progress:
                    progress.delete()
        except IntegrityError as exc:
            if other_users.exists():
                raise CheckFailed(
                    'account', 'national_code_in_use', 'This national code belongs to another account.',
                ) from exc
            raise
        return Response(UserSerializer(user).data)
BankPlan = get_plan('bank', False)[1]  # same call form as finance, so Swagger sees one serializer
CREDIT_ERRORS = {
    503: OpenApiResponse(response=CheckErrorSerializer, description='provider_unavailable: try again later.'),
}


def plan_data(request, plan):
    return BankPlan(plan, context={'request': request}).data


def ask_finnotech(func, *args):
    """Call Finnotech; if it is unavailable, answer 503."""
    try:
        return func(*args)
    except finnotech.FinnotechError as exc:
        raise CheckFailed(
            'credit_report', 'provider_unavailable', 'The credit report service is unavailable. Try again later.',
            status_code=503,
        ) from exc


def not_asked_yet(plan):
    """Each bank plan gets one credit report: asking again is refused (no second paid call)."""
    if plan.credit_assessment_id:
        raise CheckFailed('credit_report', 'already_requested', 'The credit report of this plan was already requested.')
    return plan


class CreditReportView(APIView):
    """Credit report (financial rank) of the user, saved on their bank plan. Once per plan.

    POST asks Finnotech for it. Finnotech prepares it in the background, so call GET
    until it answers 200 (202 = still being prepared).
    """
    permission_classes = [IsVerified]

    def get_throttles(self):
        return [CreditReportThrottle()] if self.request.method == 'POST' else []  # only POST is paid

    @extend_schema(
        summary='Ask for the credit report of your pending bank plan (json or pdf).',
        request=CreditReportSerializer,
        responses={
            202: BankPlan,
            400: OpenApiResponse(response=CheckErrorSerializer, description=(
                'already_requested, mobile_national_code_mismatch, or the plan is not pending.')),
            **CREDIT_ERRORS,
        },
    )
    def post(self, request, plan_id):
        serializer = CreditReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        with transaction.atomic():  # 404 / 400 before the paid call
            not_asked_yet(my_pending_plan(BankRankCredit, plan_id, user))
        assessment_id = ask_finnotech(finnotech.credit_report_start, user.national_code, user.username,
                                      serializer.validated_data['output'])
        if not assessment_id:
            raise CheckFailed('credit_report', 'mobile_national_code_mismatch',
                              'This mobile number is not registered to this national code.')
        with transaction.atomic():
            plan = not_asked_yet(my_pending_plan(BankRankCredit, plan_id, user))  # still pending, still once
            plan.credit_assessment_id = assessment_id
            plan.save(update_fields=['credit_assessment_id'])
        return Response(plan_data(request, plan), status=202)

    @extend_schema(
        summary='Get the credit report of your bank plan. 202 while it is being prepared.',
        responses={
            200: BankPlan,
            202: BankPlan,
            400: OpenApiResponse(response=CheckErrorSerializer, description=(
                'not_requested: POST first. report_failed: Finnotech could not make it; POST again.')),
            **CREDIT_ERRORS,
        },
    )
    def get(self, request, plan_id):
        plan = get_object_or_404(BankRankCredit, pk=plan_id, user=request.user)
        if plan.credit_report is not None or plan.credit_report_pdf:  # already saved
            return Response(plan_data(request, plan))
        if not plan.credit_assessment_id:
            raise CheckFailed('credit_report', 'not_requested', 'Ask for the credit report first (POST).')
        try:
            report = ask_finnotech(finnotech.credit_report, plan.credit_assessment_id)
        except finnotech.CreditReportFailed:
            BankRankCredit.objects.filter(pk=plan.pk).update(credit_assessment_id='')  # it can be asked again
            raise CheckFailed('credit_report', 'report_failed', 'Finnotech could not make the report. Ask again.')
        if report is None:
            return Response(plan_data(request, plan), status=202)
        if isinstance(report, bytes):  # PDF: saved as a private file
            plan.credit_report_pdf.save(f'credit-report-{plan.pk}.pdf', ContentFile(report), save=False)
            plan.save(update_fields=['credit_report_pdf'])  # only this field, not the admin's status
        else:
            plan.credit_report = report
            plan.save(update_fields=['credit_report'])
        return Response(plan_data(request, plan))
