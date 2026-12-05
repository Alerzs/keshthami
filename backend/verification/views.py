from django.db import IntegrityError, transaction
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
from .serializers import CheckErrorSerializer, IdentitySerializer


class IdentityThrottle(UserRateThrottle):
    scope = 'identity'  # own counter, separate from MACNA
    rate = '10/day'  # every attempt costs paid Finnotech calls


class MacnaThrottle(UserRateThrottle):
    scope = 'macna'
    rate = '10/day'  # every call is a paid Finnotech lookup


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



class MacnaView(APIView):
    """POST /verification/macna/<plan id>/: fetch the user's MACNA record and save it on their bank plan.

    Separate from submitting the plan: submit the bank plan first, then call this
    while the plan is still pending.
    """
    permission_classes = [IsVerified]
    throttle_classes = [MacnaThrottle]

    @extend_schema(
        summary='Fetch the MACNA financial record and save it on your pending bank plan.',
        request=None,
        responses={
            200: get_plan('bank', False)[1],  # same call form as finance, so Swagger sees one serializer
            503: OpenApiResponse(response=CheckErrorSerializer, description='provider_unavailable at stage macna.'),
        },
    )
    def post(self, request, plan_id):
        with transaction.atomic():  # 404 / 400 before the paid call
            my_pending_plan(BankRankCredit, plan_id, request.user)
        try:
            record = finnotech.macna_inquiry(request.user.national_code)  # None if there is no record
        except finnotech.FinnotechError as exc:
            raise CheckFailed(
                'macna', 'provider_unavailable', 'The bank record service is unavailable. Try again later.',
                status_code=503,
            ) from exc
        with transaction.atomic():
            plan = my_pending_plan(BankRankCredit, plan_id, request.user)  # still pending after the lookup
            plan.macna = record
            plan.save(update_fields=['macna'])
        return Response(get_plan('bank', False)[1](plan, context={'request': request}).data)
