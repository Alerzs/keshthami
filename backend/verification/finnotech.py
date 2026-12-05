"""Finnotech client: Shahkar (mobile + national code), legal name, postal address.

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
# Credit report: needs the user's own permission (a code Finnotech texts them).
CREDIT_SUBMIT_SCOPE = 'credit:assessment-submit-json:post'
CREDIT_SUBMIT_PDF_SCOPE = 'credit:assessment-submit-pdf:post'  # the same report as a PDF file
CREDIT_RESULT_SCOPE = 'credit:assessment-inquiry:get'
# All in one SMS, so the user can choose JSON or PDF; confirm with Finnotech that both are enabled.
CREDIT_SCOPES = f'{CREDIT_SUBMIT_SCOPE},{CREDIT_SUBMIT_PDF_SCOPE},{CREDIT_RESULT_SCOPE}'


class FinnotechError(Exception):
    """Finnotech is unavailable or rejected our credentials (not the user's data)."""


def _call(url, method='GET', headers=None, body=None):
    """One HTTP request. Returns (status code, JSON body)."""
    data = json.dumps(body).encode() if body is not None else None
    request = Request(url, data=data, method=method,
                      headers={'Content-Type': 'application/json', 'Accept': 'application/json', **(headers or {})})
    try:
        with urlopen(request, timeout=15) as response:
            return response.status, json.loads(response.read() or b'{}')
    except HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read() or b'{}')
        except json.JSONDecodeError:
            return exc.code, {}
    except (OSError, ValueError) as exc:  # network errors (URLError, timeout, reset) or a non-JSON answer
        logger.warning('Finnotech is unavailable: %s', exc)
        raise FinnotechError('Finnotech is unavailable.') from exc


def _basic():
    """Our app's own login to Finnotech (client id and secret)."""
    auth = base64.b64encode(f'{settings.FINNOTECH_CLIENT_ID}:{settings.FINNOTECH_CLIENT_SECRET}'.encode()).decode()
    return {'Authorization': f'Basic {auth}'}


def _token(scope):
    """Client-credentials token for one scope, cached until shortly before it expires."""
    token = cache.get(f'finnotech-token:{scope}')
    if token:
        return token
    status, body = _call(f'{settings.FINNOTECH_BASE_URL}/dev/v2/oauth2/token', method='POST', headers=_basic(),
                         body={'grant_type': 'client_credentials', 'nid': settings.FINNOTECH_NID,
                               'scopes': scope})
    result = body.get('result') or {}
    if status != 200 or not result.get('value'):
        logger.warning('Finnotech token request failed (%s): %s', status, body)
        raise FinnotechError('Could not get a Finnotech token.')
    lifetime = int(result.get('lifeTime', 0)) // 1000  # milliseconds -> seconds
    cache.set(f'finnotech-token:{scope}', result['value'], max(lifetime - 60, 60))
    return result['value']


def _send(scope, path, method='GET', body=None, token=None, **params):
    """Call a client operation. Returns the JSON body, or None when Finnotech says the data is wrong.

    `token` is a user's own token; without it our app's token for `scope` is used.
    """
    url = f'{settings.FINNOTECH_BASE_URL}/{path.format(client_id=settings.FINNOTECH_CLIENT_ID)}?{urlencode(params)}'
    status, data = _call(url, method=method, headers={'Authorization': f'Bearer {token or _token(scope)}'}, body=body)
    if status == 200:
        return data
    if status in (400, 404):  # the input was checked and is wrong / not found
        return None
    if status in (401, 403) and not token:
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
    """(first name, last name) of a national code, or None if not found.

    """
    
    result = _get(IDENTITY_SCOPE, 'kyc/v2/clients/{client_id}/identificationInquiry', nationalCode=national_code, birthDate=birth_date)
    if not result or not result.get('firstName'):
        return None
    return result['firstName'], result.get('lastName', '')


def postal_address(postal_code):
    """Address of a postal code, or None if not found."""
    result = _get(POSTAL_SCOPE, 'ecity/v2/clients/{client_id}/postalCode', postalCode=postal_code)
    return (result or {}).get('address') or None



# ---------- credit report: the user's permission (SMS), then two steps ----------

def credit_consent_start(mobile):
    """Finnotech texts the user a code to allow their credit report. Returns the trackId."""
    url = f'{settings.FINNOTECH_BASE_URL}/dev/v2/oauth2/authorize?' + urlencode({
        'client_id': settings.FINNOTECH_CLIENT_ID, 'response_type': 'code', 'redirect_uri': settings.FINNOTECH_REDIRECT_URI,
        'scope': CREDIT_SCOPES, 'mobile': mobile, 'auth_type': 'SMS'})
    status, data = _call(url, headers=_basic())
    track_id = (data.get('result') or {}).get('trackId')
    if status != 200 or not track_id:
        logger.warning('Finnotech consent SMS failed (%s): %s', status, data)
        raise FinnotechError('Could not send the consent SMS.')
    return track_id


def credit_consent_token(mobile, national_code, otp, track_id):
    """The user's code -> their own token: (token, lifetime in seconds), or None if the code is wrong or expired.

    Finnotech makes the token; the code alone cannot call the report and works once, for 3 minutes.
    """
    base = f'{settings.FINNOTECH_BASE_URL}/dev/v2/oauth2'
    status, data = _call(f'{base}/verify/sms', method='POST', headers=_basic(),
                         body={'mobile': mobile, 'otp': otp, 'nid': national_code, 'trackId': track_id})
    code = (data.get('result') or {}).get('code')
    if status in (200, 400, 404) and not code:  # wrong or expired code
        return None
    if status != 200:
        logger.warning('Finnotech consent check failed (%s): %s', status, data)
        raise FinnotechError('Could not check the consent code.')
    status, data = _call(f'{base}/token', method='POST', headers=_basic(), body={
        'grant_type': 'authorization_code', 'code': code, 'auth_type': 'SMS', 'redirect_uri': settings.FINNOTECH_REDIRECT_URI})
    result = data.get('result') or {}
    if status != 200 or not result.get('value'):
        logger.warning('Finnotech user token failed (%s): %s', status, data)
        raise FinnotechError('Could not get the user token.')
    return result['value'], int(result.get('lifeTime', 0)) // 1000  # milliseconds -> seconds


def credit_report_start(token, national_code, mobile, output='json'):
    """Step 1: ask for the credit report (prepared in the background), as 'json' or 'pdf'.

    Returns its assessmentId, or None if the mobile is not registered to the national code.
    """
    scope = {'json': CREDIT_SUBMIT_SCOPE, 'pdf': CREDIT_SUBMIT_PDF_SCOPE}[output]
    data = _send(scope, f'credit/v2/clients/{{client_id}}/assessmentSubmit/{output}', method='POST',
                 body={'nationalCode': national_code, 'mobileNumber': mobile}, token=token)
    return (data or {}).get('assessmentId')


def credit_report(token, assessment_id):
    """Step 2: the report, or None while it is still being prepared.

    JSON report: `creditScore`, facility totals, ... PDF report: {'contentBase64': ...}.
    """
    data = _send(CREDIT_RESULT_SCOPE, 'credit/v2/clients/{client_id}/assessmentInquiry', token=token,
                 assessmentId=assessment_id) or {}
    if data.get('status') == 'IN_PROGRESS':
        return None
    if data.get('status') == 'DONE' and data.get('outputType') != 'pdf':
        return data.get('data') or {}
    if data.get('status') == 'DONE' and data.get('contentBase64'):
        return {'contentBase64': data['contentBase64']}
    logger.warning('Finnotech credit report %s answered: %s', assessment_id, data)
    raise FinnotechError('The credit report failed.')  # unknown id or FAILED
