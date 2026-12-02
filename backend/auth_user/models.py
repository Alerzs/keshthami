import hashlib
import hmac
import secrets
from datetime import timedelta
from math import ceil
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models, transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .validators import normalize_postal_code, validate_national_code


class User(AbstractUser):
    username = models.CharField(
        _("phone number"),
        max_length=11,
        unique=True,
        validators=[RegexValidator(r"^09\d{9}$", _("Enter a valid mobile number."))],
        error_messages={
            "unique": _("A user with this phone number already exists."),
        },
    )
    first_name = models.CharField(_("first name"), max_length=150, blank=True)
    last_name = models.CharField(_("last name"), max_length=150, blank=True)
    national_code = models.CharField(
        _("national code"),
        max_length=10,
        unique=True,
        null=True,
        blank=True,
        validators=[validate_national_code],
    )
    postal_code = models.CharField(
        _("postal code"),
        max_length=10,
        null=True,
        blank=True,
        validators=[normalize_postal_code],
    )
    address = models.TextField(_("address"), blank=True)
    birth_date = models.DateField(_("birth date"), null=True, blank=True)
    is_verified = models.BooleanField(_("verified"), default=False)
    verified_at = models.DateTimeField(_("verified at"), null=True, blank=True)
    # Financial record from Finnotech MACNA, saved at verification; empty if none
    macna = models.JSONField(_("MACNA record"), null=True, blank=True)
    is_admin = models.BooleanField(_("admin"), default=False)

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = []

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            update_fields = set(update_fields)

        if not self.national_code:
            self.national_code = None
            if update_fields is not None:
                update_fields.add("national_code")

        if self.postal_code is not None and (
            update_fields is None or "postal_code" in update_fields
        ):
            if str(self.postal_code).strip():
                self.postal_code = normalize_postal_code(self.postal_code)
            else:
                self.postal_code = None

        if not self.password:
            self.set_unusable_password()
            if update_fields is not None:
                update_fields.add("password")

        if update_fields is not None:
            kwargs["update_fields"] = update_fields
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username


class OTPCooldown(Exception):
    def __init__(self, retry_after):
        self.retry_after = retry_after


class OTP(models.Model):
    class Purpose(models.TextChoices):
        LOGIN = "login", _("Login")
        PHONE_CHANGE = "phone_change", _("Phone change")

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True
    )
    phone_number = models.CharField(max_length=11)
    code = models.CharField(max_length=256)
    purpose = models.CharField(max_length=20, choices=Purpose.choices)
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(purpose="phone_change")
                | models.Q(user__isnull=False),
                name="otp_phone_change_requires_user",
            ),
        ]
        indexes = [
            models.Index(fields=["phone_number", "purpose"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.phone_number} ({self.purpose})"

    @classmethod
    def _for_phone(cls, phone_number, purpose, user_id):
        if purpose == cls.Purpose.PHONE_CHANGE and user_id is None:
            raise ValueError("A phone change challenge requires a user.")
        return cls.objects.filter(
            phone_number=phone_number, purpose=purpose, user_id=user_id
        )

    @classmethod
    def _digest(cls, phone_number, purpose, raw_code, user_id):
        payload = f"{phone_number}:{purpose}:{raw_code}"
        if user_id is not None:
            payload = f"{user_id}:{payload}"
        return hmac.new(
            settings.SECRET_KEY.encode(), payload.encode(), hashlib.sha256
        ).hexdigest()

    @classmethod
    def issue(cls, phone_number, purpose, *, user_id=None):
        _, raw_code = cls.issue_challenge(phone_number, purpose, user_id=user_id)
        return raw_code

    @classmethod
    @transaction.atomic
    def issue_challenge(cls, phone_number, purpose, *, user_id=None):
        challenges = cls._for_phone(phone_number, purpose, user_id)
        if purpose == cls.Purpose.PHONE_CHANGE:
            User.objects.select_for_update().get(pk=user_id)
        now = timezone.now()
        current = challenges.select_for_update().first()
        if current is not None and current.expires_at > now:
            retry_after = (
                settings.OTP_RESEND_SECONDS - (now - current.created_at).total_seconds()
            )
            if retry_after > 0:
                raise OTPCooldown(ceil(retry_after))
        if current is not None:
            challenges.delete()

        raw_code = (
            f"{secrets.randbelow(10**settings.OTP_LENGTH):0{settings.OTP_LENGTH}d}"
        )
        challenge = cls.objects.create(
            phone_number=phone_number,
            code=cls._digest(phone_number, purpose, raw_code, user_id),
            purpose=purpose,
            user_id=user_id,
            expires_at=now + timedelta(seconds=settings.OTP_TTL_SECONDS),
        )
        return challenge, raw_code

    @classmethod
    @transaction.atomic
    def consume(cls, phone_number, purpose, raw_code, *, user_id=None):
        challenges = cls._for_phone(phone_number, purpose, user_id)
        otp = challenges.select_for_update().first()
        if otp is None:
            return False
        now = timezone.now()
        if otp.expires_at <= now:
            challenges.filter(expires_at__lte=now).delete()
            return False
        digest = cls._digest(phone_number, purpose, raw_code, user_id)
        if len(otp.code) != len(digest) or not hmac.compare_digest(otp.code, digest):
            otp.attempts += 1
            if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
                challenges.delete()
            else:
                otp.save(update_fields=["attempts"])
            return False
        challenges.delete()
        return True
