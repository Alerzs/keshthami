from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from auth_user.models import User

from . import finnotech

TOKEN = (200, {'status': 'DONE', 'result': {'value': 'tok', 'lifeTime': 864000000}})


def done(result):
    return 200, {'status': 'DONE', 'result': result}


@override_settings(FINNOTECH_BASE_URL='https://fake', FINNOTECH_CLIENT_ID='keshthami')
class FinnotechTests(TestCase):
    """Finnotech is never called for real: `_call` returns fake answers."""

    def setUp(self):
        cache.clear()

    def test_shahkar_match_and_mismatch(self):
        with patch.object(finnotech, '_call', side_effect=[TOKEN, done({'isValid': True}), done({'isValid': False})]) as call:
            self.assertTrue(finnotech.shahkar_matches('09120000001', '0012345678'))
            self.assertFalse(finnotech.shahkar_matches('09120000001', '0012345679'))
        self.assertEqual(call.call_count, 3)  # the token was fetched once and reused
        url = call.call_args_list[1].args[0]
        self.assertIn('/facility/v2/clients/keshthami/shahkar/verify?mobile=09120000001&nationalCode=0012345678', url)

    def test_legal_name_and_address(self):
        answers = [TOKEN, done({'firstName': 'Ali', 'lastName': 'Ahmadi'}), TOKEN, done({'address': 'Tehran, Azadi St.'})]
        with patch.object(finnotech, '_call', side_effect=answers) as call:
            self.assertEqual(finnotech.legal_name('0012345678', '1370/01/01'), ('Ali', 'Ahmadi'))
            self.assertEqual(finnotech.postal_address('1234567890'), 'Tehran, Azadi St.')
        # each service asked for its own token, with its own scope
        scopes = [c.kwargs['body']['scopes'] for c in call.call_args_list if c.kwargs.get('method') == 'POST']
        self.assertEqual(scopes, [finnotech.IDENTITY_SCOPE, finnotech.POSTAL_SCOPE])

    def test_wrong_data_is_none_not_an_error(self):
        with patch.object(finnotech, '_call', side_effect=[TOKEN, (404, {}), TOKEN, (400, {})]):
            self.assertIsNone(finnotech.legal_name('0012345678', '1370/01/01'))
            self.assertIsNone(finnotech.postal_address('0000000000'))

    def test_provider_problems_raise(self):
        with patch.object(finnotech, '_call', side_effect=[TOKEN, (500, {})]):
            with self.assertRaises(finnotech.FinnotechError):
                finnotech.shahkar_matches('09120000001', '0012345678')
        with patch.object(finnotech, '_call', return_value=(401, {})):  # bad credentials
            with self.assertRaises(finnotech.FinnotechError):
                finnotech.postal_address('1234567890')


@override_settings(FINNOTECH_BASE_URL='https://fake', FINNOTECH_CLIENT_ID='keshthami')
class PostalAddressAPITests(TestCase):
    url = '/verification/postal-code/'

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.client.force_authenticate(User.objects.create(username='09120000001'))

    def test_address_is_returned(self):
        with patch.object(finnotech, 'postal_address', return_value='Tehran, Azadi St.'):
            r = self.client.get(self.url, {'postal_code': '1234567890'})
        self.assertEqual((r.status_code, r.data['address']), (200, 'Tehran, Azadi St.'))

    def test_persian_digits_are_accepted(self):
        with patch.object(finnotech, 'postal_address', return_value='Tehran') as lookup:
            r = self.client.get(self.url, {'postal_code': '۱۲۳۴۵۶۷۸۹۰'})
        self.assertEqual((r.status_code, r.data['postal_code']), (200, '1234567890'))
        lookup.assert_called_once_with('1234567890')

    def test_errors(self):
        self.assertEqual(self.client.get(self.url, {'postal_code': '123'}).status_code, 400)
        with patch.object(finnotech, 'postal_address', return_value=None):
            self.assertEqual(self.client.get(self.url, {'postal_code': '0000000000'}).status_code, 404)
        with patch.object(finnotech, 'postal_address', side_effect=finnotech.FinnotechError):
            self.assertEqual(self.client.get(self.url, {'postal_code': '1234567890'}).status_code, 503)

    def test_login_required(self):
        self.assertEqual(APIClient().get(self.url, {'postal_code': '1234567890'}).status_code, 401)
