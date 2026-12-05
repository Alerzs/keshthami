"""Finnotech client: Shahkar (mobile + national code), legal name, postal address, credit report.

Built from the Finnotech OpenAPI. Settings come from .env and stay empty until the
account is issued. Every function either returns an answer or raises FinnotechError:

- an answer (True/False, a name, an address, or None for "not found") means
  Finnotech checked the data;
- FinnotechError means Finnotech could not be asked (network, server error,
  bad credentials). The user should try again later.
"""
import base64
import json
import logging
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

# Each service has its own scope, and each scope gets its own token based on Finnotech docs.
SHAHKAR_SCOPE = 'facility:shahkar:get'
IDENTITY_SCOPE = 'kyc:identification-inquiry:get'
POSTAL_SCOPE = 'ecity:cc-postal-code-inquiry:get'
CREDIT_SUBMIT_SCOPES = {'json': 'credit:cc-assessment-submit-json:post', 'pdf': 'credit:cc-assessment-submit-pdf:post'}
CREDIT_RESULT_SCOPE = 'credit:cc-assessment-inquiry:get'


class FinnotechError(Exception):
    """Finnotech is unavailable or rejected our credentials (not the user's data)."""


class CreditReportFailed(Exception):
    """Finnotech could not make this credit report (FAILED or unknown id); a new one can be asked for."""


def _call(url, method='GET', headers=None, body=None):
    """One HTTP request. Returns (status code, JSON body)."""
    data = json.dumps(body).encode() if body is not None else None
    request = Request(url, data=data, method=method,
                      headers={'Content-Type': 'application/json', 'Accept': 'application/json', **(headers or {})})
    try:
        with urlopen(request, timeout=6) as response:  # identity makes up to 6 calls in a row: keep each short
            return response.status, json.loads(response.read() or b'{}')
    except HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read() or b'{}')
        except json.JSONDecodeError:
            return exc.code, {}
    except (OSError, ValueError) as exc:  # network errors (URLError, timeout, reset) or a non-JSON answer
        logger.warning('Finnotech is unavailable: %s', exc)
        raise FinnotechError('Finnotech is unavailable.') from exc


def _token(scope):
    """Client-credentials token for one scope, cached until shortly before it expires."""
    token = cache.get(f'finnotech-token:{scope}')
    if token:
        return token
    auth = base64.b64encode(f'{settings.FINNOTECH_CLIENT_ID}:{settings.FINNOTECH_CLIENT_SECRET}'.encode()).decode()
    status, body = _call(f'{settings.FINNOTECH_BASE_URL}/dev/v2/oauth2/token', method='POST',
                         headers={'Authorization': f'Basic {auth}'},
                         body={'grant_type': 'client_credentials', 'nid': settings.FINNOTECH_NID,
                               'scopes': scope})
    result = body.get('result') or {}
    if status != 200 or not result.get('value'):
        logger.warning('Finnotech token request failed (%s): %s', status, body)
        raise FinnotechError('Could not get a Finnotech token.')
    lifetime = int(result.get('lifeTime', 0)) // 1000  # milliseconds -> seconds
    cache.set(f'finnotech-token:{scope}', result['value'], max(lifetime - 60, 60))
    return result['value']


def _send(scope, path, method='GET', body=None, wrong=(400, 404), **params):
    """Call a client operation. Returns the JSON body, or None when Finnotech says the data is wrong.

    `wrong`: the status codes that mean "the input was checked and is wrong / not found".
    """
    url = f'{settings.FINNOTECH_BASE_URL}/{path.format(client_id=settings.FINNOTECH_CLIENT_ID)}?{urlencode(params)}'
    status, data = _call(url, method=method, headers={'Authorization': f'Bearer {_token(scope)}'}, body=body)
    if status == 200:
        return data
    if status in wrong:
        return None
    if status in (401, 403):
        cache.delete(f'finnotech-token:{scope}')  # get a fresh token next time
    logger.warning('Finnotech %s answered %s: %s', path, status, data)
    raise FinnotechError('Finnotech could not answer.')


def _get(scope, path, **params):
    """GET a lookup. Returns `result`, or None when Finnotech says the data is wrong."""
    data = _send(scope, path, **params)
    if data is None:
        return None
    if data.get('status') == 'DONE':
        return data.get('result') or {}
    logger.warning('Finnotech %s is not DONE: %s', path, data)
    raise FinnotechError('Finnotech could not answer.')


def shahkar_matches(mobile, national_code):
    """Is this mobile number registered to this national code (Shahkar)"""
    result = _get(SHAHKAR_SCOPE, 'facility/v2/clients/{client_id}/shahkar/verify', mobile=mobile, nationalCode=national_code)
    return bool(result and result.get('isValid'))


def legal_name(national_code, birth_date):
    """(first name, last name) of a national code, or None if not found. `birth_date`: Jalali 'yyyy/mm/dd'."""
    result = _get(IDENTITY_SCOPE, 'kyc/v2/clients/{client_id}/identificationInquiry', nationalCode=national_code, birthDate=birth_date)
    if not result or not result.get('firstName'):
        return None
    return result['firstName'], result.get('lastName', '')


def postal_address(postal_code):
    """Address of a postal code, or None if not found."""
    result = _get(POSTAL_SCOPE, 'ecity/v2/clients/{client_id}/postalCode', postalCode=postal_code)
    return (result or {}).get('address') or None


# ---------- credit report (financial rank): two steps, Finnotech prepares it in between ----------

def credit_report_start(national_code, mobile, output='json'):
    """Step 1: ask for the credit report, as 'json' or 'pdf'.

    Returns its assessmentId, or None if the mobile is not registered to the national code.
    """
    data = _send(CREDIT_SUBMIT_SCOPES[output], f'credit/v2/clients/{{client_id}}/ccAssessmentSubmit/{output}',
                 method='POST', body={'nationalCode': national_code, 'mobileNumber': mobile})
    return (data or {}).get('assessmentId')


def credit_report(assessment_id):
    """Step 2: the report once ready: a dict (json) or the PDF file's bytes. None while it is being prepared."""
    data = _send(CREDIT_RESULT_SCOPE, 'credit/v2/clients/{client_id}/ccAssessmentInquiry',
                 wrong=(400, 404, 422), assessmentId=assessment_id)  # 422 = FAILED
    status = (data or {}).get('status')
    if status == 'IN_PROGRESS':
        return None
    if status != 'DONE':
        logger.warning('Finnotech credit report %s failed: %s', assessment_id, data)
        raise CreditReportFailed('Finnotech could not make the credit report.')
    if data.get('outputType') == 'pdf':
        if not data.get('contentBase64'):
            raise FinnotechError('The PDF report came without its file.')  # temporary: ask again later
        return base64.b64decode(data['contentBase64'])
    return data.get('data') or {}
