import json
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from auth_user.models import User

from . import finnotech
from .exceptions import CheckFailed
from .models import IdentityProgress


CHECK_LIFETIME = timedelta(hours=24)


def require_pending_identity(user, mobile):
    if user.is_verified:
        raise CheckFailed('account', 'already_verified', 'This account is already verified.')
    if user.username != mobile:
        raise CheckFailed('account', 'mobile_changed', 'Your mobile number changed. Try again.')


@transaction.atomic
def _delete_expired_progress():
    # Bound cleanup per request and skip records another request is using.
    expired_ids = list(
        IdentityProgress.objects.select_for_update(skip_locked=True)
        .filter(expires_at__lte=timezone.now()).order_by('expires_at').values_list('pk', flat=True)[:100]
    )
    if expired_ids:
        IdentityProgress.objects.filter(pk__in=expired_ids).delete()


@transaction.atomic
def _run_check(user, stage, lookup, inputs, *, mismatch):
    # Serialize retries for this account without locking the user during a provider call.
    progress, _ = IdentityProgress.objects.select_for_update().get_or_create(
        user_id=user.pk, defaults={'expires_at': timezone.now()},
    )
    current_user = User.objects.only('username', 'is_verified').get(pk=user.pk)
    require_pending_identity(current_user, user.username)

    payload = json.dumps([user.pk, stage, *inputs])
    digest = salted_hmac('verification.identity_check', payload, algorithm='sha256').hexdigest()
    now = timezone.now().timestamp()
    checks = {name: check for name, check in progress.checks.items() if check['expires_at'] > now}
    saved = checks.get(stage)
    if saved and saved['input_digest'] == digest:
        return saved['result']

    try:
        result = lookup(*inputs)
    except finnotech.FinnotechError as exc:
        raise CheckFailed(
            stage, 'provider_unavailable', 'Verification service is unavailable. Try again later.', status_code=503,
        ) from exc
    if not result:
        raise CheckFailed(stage, *mismatch)

    expires_at = timezone.now() + CHECK_LIFETIME
    checks[stage] = {'input_digest': digest, 'result': result, 'expires_at': expires_at.timestamp()}
    progress.checks = checks
    progress.expires_at = expires_at
    progress.save(update_fields=['checks', 'expires_at'])
    return result


def check_identity(user, national_code, birth_date, postal_code):
    _delete_expired_progress()
    _run_check(
        user, 'shahkar', finnotech.shahkar_matches, (user.username, national_code),
        mismatch=('mobile_national_code_mismatch', 'This mobile number is not registered to this national code.'),
    )
    name = _run_check(
        user, 'identity', finnotech.legal_name, (national_code, birth_date.strftime('%Y/%m/%d')),
        mismatch=('identity_not_found', 'No person found with this national code and birth date.'),
    )
    address = _run_check(
        user, 'postal_address', finnotech.postal_address, (postal_code,),
        mismatch=('postal_address_not_found', 'No address found for this postal code.'),
    )
    return name, address
