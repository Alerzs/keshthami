from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import OTP
from .validators import normalize_digits, normalize_phone

User = get_user_model()


class PhoneNumberField(serializers.CharField):
    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        try:
            return normalize_phone(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)


class OTPCodeField(serializers.CharField):
    def to_internal_value(self, data):
        value = normalize_digits(super().to_internal_value(data))
        if not value.isdigit() or len(value) != settings.OTP_LENGTH:
            raise serializers.ValidationError('Enter a valid code.')
        return value


class UserSerializer(serializers.ModelSerializer):
    phone_number = serializers.CharField(source='username', read_only=True)
    has_password = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'phone_number',
            'first_name',
            'last_name',
            'national_code',
            'postal_code',
            'address',
            'birth_date',
            'is_verified',
            'verified_at',
            'has_password',
        ]
        read_only_fields = fields

    def get_has_password(self, user) -> bool:
        return user.has_usable_password()


class TokenPairResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = UserSerializer()


class SendOTPSerializer(serializers.Serializer):
    phone_number = PhoneNumberField()
    purpose = serializers.ChoiceField(choices=OTP.Purpose.choices)


class OTPDeliveryResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


class PhoneChangeSerializer(serializers.Serializer):
    phone_number = PhoneNumberField()
    code = OTPCodeField(write_only=True)


class OTPLoginSerializer(serializers.Serializer):
    phone_number = PhoneNumberField()
    code = OTPCodeField()


class SetPasswordSerializer(serializers.Serializer):
    phone_number = PhoneNumberField()
    code = OTPCodeField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = User.objects.filter(username=attrs['phone_number']).first()
        if user is None:
            raise serializers.ValidationError({
                'phone_number': 'No account is registered for this phone number.',
            })
        if not user.is_active:
            raise serializers.ValidationError({
                'phone_number': 'This account is inactive.',
            })
        try:
            validate_password(attrs['password'], user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password': exc.messages})
        attrs['user'] = user
        return attrs


class PasswordLoginSerializer(TokenObtainPairSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['phone_number'] = PhoneNumberField(write_only=True)
        self.fields.pop(self.username_field, None)

    def validate(self, attrs):
        attrs[self.username_field] = attrs.pop('phone_number')
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data
