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
    send_template(phone_number, settings.SMS_IR_TEMPLATE_ID, {'CODE': code})


def send_template(mobile, template_id, params):
    """Send an SMS.ir template to a mobile number using a mapping of parameter names to values."""
    payload = json.dumps({
        'mobile': mobile.removeprefix('0'),
        'templateId': template_id,
        'parameters': [{'name': name, 'value': str(value)} for name, value in params.items()],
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
            raw = response.read()
    except HTTPError as exc:
        logger.warning('sms.ir rejected the template request with HTTP %s', exc.code)
        raise SMSError('Could not send the SMS.') from exc
    except (URLError, TimeoutError) as exc:
        logger.warning('sms.ir is unavailable')
        raise SMSError('Could not send the SMS.') from exc

    try:
        body = json.loads(raw) if raw else {}
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        logger.warning('sms.ir returned a non-JSON response')
        raise SMSError('Could not send the SMS.') from exc

    if not isinstance(body, dict) or body.get('status') != 1:
        logger.warning('sms.ir did not accept the template request')
        raise SMSError('Could not send the SMS.')
