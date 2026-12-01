import json
from datetime import timedelta
from unittest.mock import MagicMock, patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from auth_user.models import OTP, OTPCooldown
from auth_user.permissions import IsAdmin, IsVerified
from auth_user.sms import SMSError, send_otp

User = get_user_model()
PHONE = '09121234567'


class UserModelTests(TestCase):
    def test_password_is_optional(self):
        user = User.objects.create(username=PHONE, first_name='Ali', last_name='Rezaei')
        self.assertFalse(user.has_usable_password())
        self.assertEqual(str(user), PHONE)

    def test_national_code_blank_is_stored_as_null(self):
        first = User.objects.create(username='09120000001', national_code='')
        second = User.objects.create(username='09120000002', national_code=None)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertIsNone(first.national_code)
        self.assertIsNone(second.national_code)


class OTPModelTests(TestCase):
    def test_consume_deletes_the_code(self):
        raw = OTP.issue(PHONE, OTP.Purpose.LOGIN)
        self.assertTrue(OTP.consume(PHONE, OTP.Purpose.LOGIN, raw))
        self.assertFalse(OTP.objects.filter(phone_number=PHONE).exists())
        self.assertFalse(OTP.consume(PHONE, OTP.Purpose.LOGIN, raw))

    def test_expired_code_is_rejected_for_that_phone_only(self):
        other = '09120000099'
        expired = timezone.now() - timedelta(seconds=1)
        OTP.objects.create(
            phone_number=PHONE,
            code='expired',
            purpose=OTP.Purpose.LOGIN,
            expires_at=expired,
        )
        OTP.objects.create(
            phone_number=other,
            code='expired',
            purpose=OTP.Purpose.LOGIN,
            expires_at=expired,
        )

        self.assertEqual(OTP.objects.count(), 2)
        self.assertFalse(OTP.consume(PHONE, OTP.Purpose.LOGIN, '12345'))
        self.assertFalse(OTP.objects.filter(phone_number=PHONE).exists())
        self.assertTrue(OTP.objects.filter(phone_number=other).exists())

        OTP.issue(PHONE, OTP.Purpose.LOGIN)
        self.assertEqual(OTP.objects.filter(phone_number=PHONE).count(), 1)
        self.assertTrue(OTP.objects.filter(phone_number=other).exists())

    def test_code_is_stored_as_hmac(self):
        raw = OTP.issue(PHONE, OTP.Purpose.LOGIN)
        stored = OTP.objects.get(phone_number=PHONE).code
        self.assertNotEqual(stored, raw)
        self.assertEqual(len(stored), 64)
        self.assertNotIn('pbkdf2', stored)

    def test_too_many_attempts_delete_the_code(self):
        raw = OTP.issue(PHONE, OTP.Purpose.LOGIN)
        wrong = '00000' if raw != '00000' else '11111'
        for _ in range(4):
            self.assertFalse(OTP.consume(PHONE, OTP.Purpose.LOGIN, wrong))
        self.assertEqual(OTP.objects.count(), 1)
        self.assertFalse(OTP.consume(PHONE, OTP.Purpose.LOGIN, wrong))
        self.assertEqual(OTP.objects.count(), 0)

    def test_resend_is_rate_limited(self):
        OTP.issue(PHONE, OTP.Purpose.LOGIN)
        with self.assertRaises(OTPCooldown):
            OTP.issue(PHONE, OTP.Purpose.LOGIN)

    def test_login_code_cannot_set_a_password(self):
        raw = OTP.issue(PHONE, OTP.Purpose.LOGIN)
        self.assertFalse(OTP.consume(PHONE, OTP.Purpose.PASSWORD_SET, raw))
        self.assertTrue(OTP.objects.filter(purpose=OTP.Purpose.LOGIN).exists())


class SMSTests(TestCase):
    @patch('auth_user.sms.urlopen')
    def test_verify_request_uses_service_line_template(self, urlopen):
        response = MagicMock()
        response.read.return_value = b'{"status": 1, "message": "ok"}'
        response.__enter__.return_value = response
        urlopen.return_value = response

        send_otp(PHONE, '54321')

        request = urlopen.call_args.args[0]
        body = json.loads(request.data.decode())
        self.assertEqual(request.full_url, 'https://api.sms.ir/v1/send/verify')
        self.assertEqual(body['mobile'], '9121234567')
        self.assertEqual(body['templateId'], settings.SMS_IR_TEMPLATE_ID)
        self.assertEqual(body['parameters'], [{'name': 'CODE', 'value': '54321'}])
        self.assertEqual(request.get_header('X-api-key'), settings.SMS_IR_API_KEY)


class AuthAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def _send(self, purpose, phone=PHONE):
        sent = {}

        def capture(_phone, code):
            sent['code'] = code

        with patch('auth_user.views.send_otp', side_effect=capture):
            response = self.client.post(
                reverse('otp-send'),
                {'phone_number': phone, 'purpose': purpose},
                format='json',
            )
        return response, sent.get('code')

    def test_otp_login_creates_user_and_returns_jwt(self):
        response, code = self._send(OTP.Purpose.LOGIN, phone='۰۹۱۲۱۲۳۴۵۶۷')
        self.assertEqual(response.status_code, 200, response.content)

        login = self.client.post(
            reverse('otp-login'),
            {'phone_number': PHONE, 'code': code},
            format='json',
        )
        self.assertEqual(login.status_code, 200, login.content)
        self.assertIn('access', login.data)
        self.assertIn('refresh', login.data)
        user = User.objects.get(username=PHONE)
        self.assertFalse(user.has_usable_password())
        self.assertFalse(OTP.objects.filter(phone_number=PHONE).exists())

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        profile = self.client.patch(
            reverse('profile'),
            {'first_name': 'Sara', 'last_name': 'Ahmadi', 'national_code': '0499370899'},
            format='json',
        )
        self.assertEqual(profile.status_code, 200, profile.content)
        self.assertEqual(profile.data['phone_number'], PHONE)
        self.assertEqual(profile.data['national_code'], '0499370899')
        self.assertFalse(profile.data['has_password'])

    def test_set_password_then_password_login(self):
        User.objects.create(username=PHONE)
        response, code = self._send(OTP.Purpose.PASSWORD_SET)
        self.assertEqual(response.status_code, 200, response.content)

        updated = self.client.post(
            reverse('otp-set-password'),
            {'phone_number': PHONE, 'code': code, 'password': 'a-strong-pass-1'},
            format='json',
        )
        self.assertEqual(updated.status_code, 200, updated.content)
        self.assertTrue(User.objects.get(username=PHONE).has_usable_password())

        token = self.client.post(
            reverse('token-obtain'),
            {'phone_number': PHONE, 'password': 'a-strong-pass-1'},
            format='json',
        )
        self.assertEqual(token.status_code, 200, token.content)
        refresh = self.client.post(
            reverse('token-refresh'),
            {'refresh': token.data['refresh']},
            format='json',
        )
        self.assertEqual(refresh.status_code, 200, refresh.content)
        self.assertIn('access', refresh.data)

    def test_otp_only_user_cannot_login_with_password(self):
        User.objects.create(username=PHONE)
        response = self.client.post(
            reverse('token-obtain'),
            {'phone_number': PHONE, 'password': 'irrelevant-password'},
            format='json',
        )
        self.assertEqual(response.status_code, 401)

    def test_failed_sms_does_not_keep_the_code(self):
        with patch('auth_user.views.send_otp', side_effect=SMSError('failed')):
            response = self.client.post(
                reverse('otp-send'),
                {'phone_number': PHONE, 'purpose': OTP.Purpose.LOGIN},
                format='json',
            )
        self.assertEqual(response.status_code, 502)
        self.assertFalse(OTP.objects.filter(phone_number=PHONE).exists())

    def test_password_set_requires_an_account(self):
        response, code = self._send(OTP.Purpose.PASSWORD_SET)
        self.assertEqual(response.status_code, 400)
        self.assertIsNone(code)

    def test_inactive_user_is_rejected_without_spending_the_code(self):
        User.objects.create(username=PHONE, is_active=False)
        raw = OTP.issue(PHONE, OTP.Purpose.LOGIN)
        response = self.client.post(
            reverse('otp-login'),
            {'phone_number': PHONE, 'code': raw},
            format='json',
        )
        self.assertEqual(response.status_code, 403)
        self.assertTrue(OTP.objects.filter(phone_number=PHONE).exists())


class AccountPermissionTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def _request(self, user):
        request = self.factory.get('/')
        request.user = user
        return request

    def test_verified_user_is_allowed(self):
        user = User.objects.create(username=PHONE, is_verified=True)
        self.assertTrue(IsVerified().has_permission(self._request(user), object()))

    def test_unverified_user_is_denied(self):
        user = User.objects.create(username='09120000003')
        self.assertFalse(IsVerified().has_permission(self._request(user), object()))

    def test_admin_user_is_allowed(self):
        user = User.objects.create(username='09120000004', is_admin=True)
        self.assertTrue(IsAdmin().has_permission(self._request(user), object()))

    def test_non_admin_user_is_denied(self):
        user = User.objects.create(username='09120000005', is_superuser=True)
        self.assertFalse(IsAdmin().has_permission(self._request(user), object()))
