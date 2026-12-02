from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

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
            'macna',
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
