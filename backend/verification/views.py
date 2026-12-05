import base64

from django.core.cache import cache
from django.core.files.base import ContentFile
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers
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
from .serializers import CheckErrorSerializer, CreditOTPSerializer, IdentitySerializer


class IdentityThrottle(UserRateThrottle):
    scope = 'identity'  # own counter, separate from the credit report
    rate = '10/day'  # every attempt costs paid Finnotech calls


class CreditConsentThrottle(UserRateThrottle):
    scope = 'credit_consent'
    rate = '10/day'  # every call sends an SMS


class CreditReportThrottle(UserRateThrottle):
    scope = 'credit_report'
    rate = '10/day'  # every new report is a paid Finnotech call; also limits code guessing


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


def plan_data(request, plan):
    return BankPlan(plan, context={'request': request}).data


def ask_finnotech(func, *args):
    try:
        return func(*args)
    except finnotech.FinnotechError as exc:
        raise CheckFailed(
            'credit_report', 'provider_unavailable', 'The credit report service is unavailable. Try again later.',
            status_code=503,
        ) from exc



# Kept in the (database) cache, per user: they expire by themselves.
CONSENT_KEY = 'credit-consent:{}'  # trackId of the consent SMS, 3 minutes
TOKEN_KEY = 'credit-token:{}'  # the user's own Finnotech token, as long as Finnotech says it lasts


def report_not_asked(plan):
    """Each bank plan gets one credit report.

    Asking again is allowed only when the last request can't be read anymore (the token expired before the report).
    """
    saved = plan.credit_report is not None or plan.credit_report_pdf
    waiting = plan.credit_assessment_id and cache.get(TOKEN_KEY.format(plan.user_id))
    if saved or waiting:
        raise CheckFailed('credit_report', 'already_requested', 'The credit report of this plan was already requested.')
    return plan


class CreditConsentView(APIView):
    """POST /verification/credit-report/<plan id>/consent/: step 0, Finnotech texts the user a code.

    The credit report needs the user's own permission. Send the code with
    POST /verification/credit-report/<plan id>/ within 3 minutes.
    """
    permission_classes = [IsVerified]
    throttle_classes = [CreditConsentThrottle]

    @extend_schema(
        summary='Text the user a code to allow the credit report of their pending bank plan.',
        request=None,
        responses={
            202: inline_serializer('CreditConsent', {'detail': serializers.CharField()}),
            400: OpenApiResponse(response=CheckErrorSerializer, description='already_requested, or the plan is not pending.'),
            503: OpenApiResponse(response=CheckErrorSerializer, description='provider_unavailable at stage credit_report.'),
        },
    )
    def post(self, request, plan_id):
        with transaction.atomic():  # 404 / 400 before the SMS
            report_not_asked(my_pending_plan(BankRankCredit, plan_id, request.user))
        track_id = ask_finnotech(finnotech.credit_consent_start, request.user.username)
        cache.set(CONSENT_KEY.format(request.user.pk), track_id, 180)
        return Response({'detail': 'The code was sent by SMS. It is valid for 3 minutes.'}, status=202)


class CreditReportView(APIView):
    """Credit report (financial rank) of the user, saved on their bank plan.

    Only once per bank plan.
    1. POST .../consent/  Finnotech texts the user a code.
    2. POST with {"otp": code}  the code becomes the user's token, and the report is requested.
    3. GET until it answers 200 (202 = still being prepared). A PDF report comes as credit_report_pdf.
    """
    permission_classes = [IsVerified]

    def get_throttles(self):
        return [CreditReportThrottle()] if self.request.method == 'POST' else []  # only POST is paid

    @extend_schema(
        summary='Send the SMS code and ask for the credit report of your pending bank plan.',
        request=CreditOTPSerializer,
        responses={
            202: BankPlan,
            400: OpenApiResponse(response=CheckErrorSerializer, description=(
                'already_requested, consent_required, wrong_code, mobile_national_code_mismatch, '
                'or the plan is not pending.')),
            503: OpenApiResponse(response=CheckErrorSerializer, description='provider_unavailable at stage credit_report.'),
        },
    )
    def post(self, request, plan_id):
        serializer = CreditOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        with transaction.atomic():  # 404 / 400 before the paid call
            report_not_asked(my_pending_plan(BankRankCredit, plan_id, user))
        track_id = cache.get(CONSENT_KEY.format(user.pk))
        if not track_id:
            raise CheckFailed('credit_report', 'consent_required', 'Ask for the SMS code first; it lasts 3 minutes.')
        token = ask_finnotech(finnotech.credit_consent_token, user.username, user.national_code,
                              serializer.validated_data['otp'], track_id)
        if not token:
            raise CheckFailed('credit_report', 'wrong_code', 'The code is wrong or expired.')
        value, lifetime = token
        cache.delete(CONSENT_KEY.format(user.pk))  # the code works once
        assessment_id = ask_finnotech(finnotech.credit_report_start, value, user.national_code, user.username,
                                      serializer.validated_data['output'])
        if not assessment_id:
            raise CheckFailed('credit_report', 'mobile_national_code_mismatch',
                              'This mobile number is not registered to this national code.')
        with transaction.atomic():
            plan = report_not_asked(my_pending_plan(BankRankCredit, plan_id, user))  # still pending, still once
            plan.credit_assessment_id = assessment_id
            plan.save(update_fields=['credit_assessment_id'])
        cache.set(TOKEN_KEY.format(user.pk), value, max(lifetime - 60, 60))
        return Response(plan_data(request, plan), status=202)

    @extend_schema(
        summary='Get the credit report of your bank plan. 202 while it is being prepared.',
        responses={
            200: BankPlan,
            202: BankPlan,
            400: OpenApiResponse(response=CheckErrorSerializer, description='not_requested or consent_required.'),
            503: OpenApiResponse(response=CheckErrorSerializer, description='provider_unavailable at stage credit_report.'),
        },
    )
    def get(self, request, plan_id):
        plan = get_object_or_404(BankRankCredit, pk=plan_id, user=request.user)
        if plan.credit_report is None and not plan.credit_report_pdf:  # not saved yet
            if not plan.credit_assessment_id:
                raise CheckFailed('credit_report', 'not_requested', 'Ask for the credit report first (POST).')
            token = cache.get(TOKEN_KEY.format(request.user.pk))
            if not token:
                raise CheckFailed('credit_report', 'consent_required', 'The permission expired. Ask for it again.')
            report = ask_finnotech(finnotech.credit_report, token, plan.credit_assessment_id)
            if report is None:
                return Response(plan_data(request, plan), status=202)
            if 'contentBase64' in report:  # PDF report: saved as a private file
                pdf = ContentFile(base64.b64decode(report['contentBase64']))
                plan.credit_report_pdf.save(f'credit-report-{plan.pk}.pdf', pdf, save=False)
                plan.save(update_fields=['credit_report_pdf'])  # only this field, not the admin's status
            else:
                plan.credit_report = report
                plan.save(update_fields=['credit_report'])
        return Response(plan_data(request, plan))
