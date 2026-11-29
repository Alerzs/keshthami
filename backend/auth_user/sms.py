import json
import logging
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings

logger = logging.getLogger(__name__)

VERIFY_URL = 'https://api.sms.ir/v1/send/verify'


class SMSError(Exception):
    pass


def send_otp(phone_number, code):
    """Send an OTP through the sms.ir service line (خط خدماتی) verify API."""
    mobile = phone_number[1:] if phone_number.startswith('0') else phone_number
    payload = json.dumps({
        'mobile': mobile,
        'templateId': settings.SMS_IR_TEMPLATE_ID,
        'parameters': [{'name': 'CODE', 'value': code}],
    }).encode()
    request = Request(
        VERIFY_URL,
        data=payload,
        headers={
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'x-api-key': settings.SMS_IR_API_KEY,
        },
        method='POST',
    )
    try:
        with urlopen(request, timeout=10) as response:
            raw = response.read().decode()
    except HTTPError as exc:
        logger.warning('sms.ir rejected the OTP request: %s', exc.read().decode(errors='replace'))
        raise SMSError('Could not send the verification code.') from exc
    except (URLError, TimeoutError) as exc:
        logger.warning('sms.ir is unavailable: %s', exc)
        raise SMSError('Could not send the verification code.') from exc

    try:
        body = json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:
        logger.warning('sms.ir returned a non-JSON response')
        raise SMSError('Could not send the verification code.') from exc

    if body.get('status') != 1:
        logger.warning('sms.ir returned status %s: %s', body.get('status'), body.get('message'))
        raise SMSError('Could not send the verification code.')
