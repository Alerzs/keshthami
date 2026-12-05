import logging
from importlib import import_module

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle, UserRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView as JWTTokenRefreshView

from .models import OTP, OTPCooldown
from .serializers import (
    OTPDeliveryResponseSerializer,
    OTPLoginSerializer,
    PhoneChangeSerializer,
    SendOTPSerializer,
    TokenPairResponseSerializer,
    UserSerializer,
)
from .sms import SMSError, send_otp
from .validators import normalize_phone

User = get_user_model()
logger = logging.getLogger(__name__)


# ---------- throttles: every code is a paid SMS ----------

class OTPSendIPThrottle(SimpleRateThrottle):
    """Each IP: 20 codes an hour, so a script cannot text many numbers.

    20, not fewer: many mobile users share one IP (carrier NAT).
    """
    scope = 'otp_send_ip'
    rate = '20/hour'

    def get_cache_key(self, request, view):
        return self.cache_format % {'scope': self.scope, 'ident': self.get_ident(request)}


class OTPSendPhoneThrottle(SimpleRateThrottle):
    """Each mobile number: 10 codes a day (on top of the 60-second wait between codes)."""
    scope = 'otp_send_phone'
    rate = '10/day'

    def get_cache_key(self, request, view):
        try:  # the same number written differently (+98, Persian digits) counts once
            phone = normalize_phone(request.data.get('phone_number', ''))
        except (DjangoValidationError, AttributeError):
            return None  # not a mobile number: the serializer rejects it
        return self.cache_format % {'scope': self.scope, 'ident': phone}


class PhoneChangeThrottle(UserRateThrottle):
    scope = 'phone_change'
    rate = '10/day'  # a verified account's new number is checked with paid Shahkar


def token_pair(user):
    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "user": UserSerializer(user).data,
    }


def deliver_otp(phone, purpose, *, user_id=None):
    try:
        challenge, code = OTP.issue_challenge(phone, purpose, user_id=user_id)
    except OTPCooldown as exc:
        return Response(
            {
                "detail": "Please wait before requesting a new code.",
                "retry_after": exc.retry_after,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    try:
        send_otp(phone, code)
    except SMSError:
        OTP.objects.filter(pk=challenge.pk).delete()
        return Response(
            {"detail": "Could not send the verification code."},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    return Response({"detail": "Verification code sent."})


class SendOTPView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OTPSendIPThrottle, OTPSendPhoneThrottle]

    @extend_schema(
        summary="Send a one-time code for login or a mobile number change.",
        description=(
            "`purpose=login` is public. "
            "`purpose=phone_change` requires a bearer access token and `IsAuthenticated`."
        ),
        request=SendOTPSerializer,
        responses={
            200: OTPDeliveryResponseSerializer,
            401: OpenApiResponse(description=(
                "A bearer access token is missing for `phone_change`, or the supplied "
                "access token is invalid or expired."
            )),
            403: OpenApiResponse(description="The account requesting a login code is inactive."),
        },
    )
    def post(self, request):
        serializer = SendOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data["phone_number"]
        purpose = serializer.validated_data["purpose"]

        if purpose == OTP.Purpose.PHONE_CHANGE:
            if not IsAuthenticated().has_permission(request, self):
                self.permission_denied(request)
            validate_new_phone(request.user, phone)
            return deliver_otp(phone, purpose, user_id=request.user.pk)

        user = User.objects.filter(username=phone).first()

        if user is not None and not user.is_active:
            raise PermissionDenied("This account is inactive.")

        return deliver_otp(phone, purpose)


class OTPLoginView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Log in or register with a phone number and one-time code.",
        request=OTPLoginSerializer,
        responses={
            200: TokenPairResponseSerializer,
            403: OpenApiResponse(description="The account is inactive."),
        },
    )
    @transaction.atomic
    def post(self, request):
        serializer = OTPLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data["phone_number"]
        user = User.objects.select_for_update().filter(username=phone).first()
        if user is not None and not user.is_active:
            raise PermissionDenied("This account is inactive.")

        if not OTP.consume(phone, OTP.Purpose.LOGIN, serializer.validated_data["code"]):
            return Response(
                {"code": "Invalid or expired code."}, status=status.HTTP_400_BAD_REQUEST
            )

        if user is None:
            user, _created = User.objects.get_or_create(username=phone)
            if not user.is_active:
                raise PermissionDenied("This account is inactive.")
        return Response(token_pair(user))


class ProfileView(APIView):
    @extend_schema(
        summary="Return the signed-in user profile.", responses={200: UserSerializer}
    )
    def get(self, request):
        return Response(UserSerializer(request.user).data)


def validate_new_phone(user, phone):
    if phone == user.username:
        raise ValidationError({"phone_number": "Enter a different mobile number."})
    if User.objects.filter(username=phone).exists():
        raise ValidationError(
            {"phone_number": "A user with this phone number already exists."}
        )


class ShahkarUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Mobile ownership verification is temporarily unavailable."
    default_code = "shahkar_unavailable"


def require_shahkar_match(phone, national_code):
    try:
        # Import on demand so the auth app can run before the verification app is merged.
        matches = import_module("verification.finnotech").shahkar_matches(
            phone, national_code
        )
    except Exception as exc:
        logger.warning(
            "Shahkar could not verify the phone change (%s)", type(exc).__name__
        )
        raise ShahkarUnavailable() from exc
    if matches is not True:
        raise ValidationError(
            {"phone_number": "The mobile number does not match your national code."}
        )


class PhoneChangeView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [PhoneChangeThrottle]

    @extend_schema(
        summary="Change the mobile number using the one-time code sent to the new number.",
        request=PhoneChangeSerializer,
        responses={200: UserSerializer},
    )
    def put(self, request):
        serializer = PhoneChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data["phone_number"]
        user = request.user
        validate_new_phone(user, phone)

        purpose = OTP.Purpose.PHONE_CHANGE
        if not OTP.consume(
            phone, purpose, serializer.validated_data["code"], user_id=user.pk
        ):
            raise ValidationError({"code": "Invalid or expired code."})

        if user.is_verified:
            if not user.national_code:
                raise ValidationError(
                    {
                        "national_code": "A national code is required to verify the new number."
                    }
                )
            require_shahkar_match(phone, user.national_code)

        # The provider result only applies to the account state used for the lookup.
        current_account = User.objects.filter(
            pk=user.pk,
            username=user.username,
            national_code=user.national_code,
            is_verified=user.is_verified,
            is_active=True,
        )
        try:
            with transaction.atomic():
                if not current_account.update(username=phone):
                    raise ValidationError(
                        {"phone_number": "Your account changed. Request a new code."}
                    )
                OTP.objects.filter(user_id=user.pk, purpose=purpose).delete()
        except IntegrityError:
            validate_new_phone(user, phone)
            raise

        user.refresh_from_db()
        return Response(UserSerializer(user).data)


@extend_schema_view(
    post=extend_schema(
        summary="Exchange a refresh token for a new access token.",
        description="Send the refresh JWT in the `refresh` field of the request body.",
        responses={
            200: TokenRefreshSerializer,
            401: OpenApiResponse(description="The refresh token is invalid or expired, or the account is inactive."),
        },
    ),
)
class TokenRefreshView(JWTTokenRefreshView):
    pass
