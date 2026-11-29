import secrets
from datetime import timedelta
from math import ceil
from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .validators import validate_national_code


class User(AbstractUser):
    username = models.CharField(
        _('phone number'),
        max_length=11,
        unique=True,
        validators=[RegexValidator(r'^09\d{9}$', _('Enter a valid mobile number.'))],
        error_messages={
            'unique': _('A user with this phone number already exists.'),
        },
    )
    first_name = models.CharField(_('first name'), max_length=150, blank=True)
    last_name = models.CharField(_('last name'), max_length=150, blank=True)
    national_code = models.CharField(
        _('national code'),
        max_length=10,
        unique=True,
        null=True,
        blank=True,
        validators=[validate_national_code],
    )
    is_verified = models.BooleanField(_('verified'), default=False)
    is_admin = models.BooleanField(_('admin'), default=False)
    password = models.CharField(_('password'), max_length=128, blank=True)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = []

    def save(self, *args, **kwargs):
        update_fields = kwargs.get('update_fields')
        if update_fields is not None:
            update_fields = set(update_fields)

        if not self.national_code:
            self.national_code = None
            if update_fields is not None:
                update_fields.add('national_code')

        if not self.password:
            self.set_unusable_password()
            if update_fields is not None:
                update_fields.add('password')

        if update_fields is not None:
            kwargs['update_fields'] = update_fields
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username


class OTPCooldown(Exception):
    def __init__(self, retry_after):
        self.retry_after = retry_after


class OTPManager(models.Manager):
    def get_queryset(self):
        queryset = super().get_queryset()
        queryset.filter(expires_at__lte=timezone.now()).delete()
        return queryset


class OTP(models.Model):
    class Purpose(models.TextChoices):
        LOGIN = 'login', _('Login')
        PASSWORD_SET = 'password_set', _('Password set')

    phone_number = models.CharField(max_length=11)
    code = models.CharField(max_length=256)
    purpose = models.CharField(max_length=20, choices=Purpose.choices)
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    objects = OTPManager()

    class Meta:
        indexes = [
            models.Index(fields=['phone_number', 'purpose']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.phone_number} ({self.purpose})'

    @classmethod
    def issue(cls, phone_number, purpose):
        now = timezone.now()
        current = cls.objects.filter(
            phone_number=phone_number,
            purpose=purpose,
        ).first()
        if current is not None:
            retry_after = settings.OTP_RESEND_SECONDS - (now - current.created_at).total_seconds()
            if retry_after > 0:
                raise OTPCooldown(ceil(retry_after))
            cls.objects.filter(phone_number=phone_number, purpose=purpose).delete()

        raw_code = f'{secrets.randbelow(10 ** settings.OTP_LENGTH):0{settings.OTP_LENGTH}d}'
        cls.objects.create(
            phone_number=phone_number,
            code=make_password(raw_code),
            purpose=purpose,
            expires_at=now + timedelta(seconds=settings.OTP_TTL_SECONDS),
        )
        return raw_code

    @classmethod
    def consume(cls, phone_number, purpose, raw_code):
        otp = cls.objects.filter(phone_number=phone_number, purpose=purpose).first()
        if otp is None or not check_password(raw_code, otp.code):
            if otp is not None:
                otp.attempts += 1
                if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
                    cls.objects.filter(phone_number=phone_number, purpose=purpose).delete()
                else:
                    otp.save(update_fields=['attempts'])
            return False
        cls.objects.filter(phone_number=phone_number, purpose=purpose).delete()
        return True
