import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

_DIGIT_TRANSLATION = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def normalize_digits(value):
    return str(value).translate(_DIGIT_TRANSLATION).strip()


def normalize_phone(value):
    phone = re.sub(r'[\s\-()]', '', normalize_digits(value))
    if phone.startswith('+98'):
        phone = '0' + phone[3:]
    elif phone.startswith('0098'):
        phone = '0' + phone[4:]
    elif phone.startswith('98') and len(phone) == 12:
        phone = '0' + phone[2:]
    if not re.fullmatch(r'09\d{9}', phone):
        raise ValidationError(_('Enter a valid mobile number.'))
    return phone


def normalize_postal_code(value):
    code = normalize_digits(value)
    if not re.fullmatch(r'[0-9]{10}', code):
        raise ValidationError(_('Enter a valid 10-digit postal code.'))
    return code


def validate_national_code(value):
    if value in (None, ''):
        return
    code = normalize_digits(value)
    if not re.fullmatch(r'\d{10}', code) or len(set(code)) == 1:
        raise ValidationError(_('Enter a valid national code.'))
    total = sum(int(code[i]) * (10 - i) for i in range(9))
    remainder = total % 11
    expected = remainder if remainder < 2 else 11 - remainder
    if int(code[9]) != expected:
        raise ValidationError(_('Enter a valid national code.'))
