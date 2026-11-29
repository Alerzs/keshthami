from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import OTP, OTPCooldown
from .serializers import (
    OTPLoginSerializer,
    PasswordLoginSerializer,
    SendOTPSerializer,
    SetPasswordSerializer,
    UserSerializer,
)
from .sms import SMSError, send_otp

User = get_user_model()


def token_pair(user):
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': UserSerializer(user).data,
    }


class SendOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SendOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data['phone_number']
        purpose = serializer.validated_data['purpose']
        user = User.objects.filter(username=phone).first()

        if user is not None and not user.is_active:
            raise PermissionDenied('This account is inactive.')
        if purpose == OTP.Purpose.PASSWORD_SET and user is None:
            raise ValidationError({
                'phone_number': 'No account is registered for this phone number.',
            })

        try:
            code = OTP.issue(phone, purpose)
        except OTPCooldown as exc:
            return Response(
                {
                    'detail': 'Please wait before requesting a new code.',
                    'retry_after': exc.retry_after,
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        try:
            send_otp(phone, code)
        except SMSError:
            OTP.objects.filter(phone_number=phone, purpose=purpose).delete()
            return Response(
                {'detail': 'Could not send the verification code.'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response({'detail': 'Verification code sent.'})


class OTPLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = OTPLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data['phone_number']
        user = User.objects.filter(username=phone).first()
        if user is not None and not user.is_active:
            raise PermissionDenied('This account is inactive.')

        if not OTP.consume(phone, OTP.Purpose.LOGIN, serializer.validated_data['code']):
            raise ValidationError({'code': 'Invalid or expired code.'})

        if user is None:
            user, _created = User.objects.get_or_create(username=phone)
            if not user.is_active:
                raise PermissionDenied('This account is inactive.')
        return Response(token_pair(user))


class SetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']

        if not OTP.consume(user.username, OTP.Purpose.PASSWORD_SET, serializer.validated_data['code']):
            raise ValidationError({'code': 'Invalid or expired code.'})

        user.set_password(serializer.validated_data['password'])
        user.save(update_fields=['password'])
        return Response(token_pair(user))


class PasswordLoginView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = PasswordLoginSerializer


class ProfileView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
