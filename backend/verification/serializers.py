import jdatetime
from rest_framework import serializers

from auth_user.validators import normalize_digits, normalize_postal_code, validate_national_code


class CreditOTPSerializer(serializers.Serializer):
    otp = serializers.CharField(max_length=20, help_text='The code Finnotech texted the user.')
    output = serializers.ChoiceField(['json', 'pdf'], default='json',
                                     help_text='json: saved in credit_report. pdf: saved as the file credit_report_pdf.')


class CheckErrorSerializer(serializers.Serializer):
    stage = serializers.CharField()
    code = serializers.CharField()
    detail = serializers.CharField()


class IdentitySerializer(serializers.Serializer):
    """Input of POST /verification/identity/. Persian digits are accepted everywhere."""
    national_code = serializers.CharField()
    postal_code = serializers.CharField()
    birth_date = serializers.CharField(help_text='Jalali, yyyy/mm/dd, e.g. 1373/01/25')

    def validate_national_code(self, value):
        value = normalize_digits(value)
        validate_national_code(value)
        return value

    def validate_postal_code(self, value):
        return normalize_postal_code(value)

    def validate_birth_date(self, value):
        """Returns a jdatetime.date: Jalali for Finnotech, .togregorian() for the database."""
        try:
            return jdatetime.datetime.strptime(normalize_digits(value), '%Y/%m/%d').date()
        except ValueError:
            raise serializers.ValidationError('Enter the Jalali birth date as yyyy/mm/dd, e.g. 1373/01/25.')
