import json
from datetime import date, timedelta
from unittest.mock import MagicMock, patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from auth_user.models import OTP, OTPCooldown
from auth_user.permissions import IsAdmin, IsVerified
from auth_user.sms import SMSError, send_otp, send_template

User = get_user_model()
PHONE = '09121234567'


class UserModelTests(TestCase):
    def test_password_is_optional(self):
        user = User.objects.create(username=PHONE, first_name='Ali', last_name='Rezaei')
        self.assertFalse(user.has_usable_password())
        self.assertEqual(str(user), PHONE)

    def test_staff_can_log_into_django_admin_with_phone_and_password(self):
        password = 'a-strong-test-pass-1'
        User.objects.create_user(username=PHONE, password=password, is_staff=True)
        admin_index = reverse('admin:index')

        response = self.client.post(
            reverse('admin:login'),
            {'username': PHONE, 'password': password, 'next': admin_index},
        )

        self.assertRedirects(response, admin_index)

    def test_national_code_blank_is_stored_as_null(self):
        first = User.objects.create(username='09120000001', national_code='')
        second = User.objects.create(username='09120000002', national_code=None)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertIsNone(first.national_code)
        self.assertIsNone(second.national_code)

    def test_postal_code_preserves_leading_zeroes_and_can_be_shared(self):
        for phone in (PHONE, '09120000002'):
            User.objects.create(username=phone, postal_code='۰۱۲۳۴۵۶۷۸۹')
        self.assertEqual(User.objects.filter(postal_code='0123456789').count(), 2)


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

    def test_phone_change_code_cannot_be_used_to_log_in(self):
        user = User.objects.create(username='09120000007')
        raw = OTP.issue(PHONE, OTP.Purpose.PHONE_CHANGE, user_id=user.pk)
        self.assertFalse(OTP.consume(PHONE, OTP.Purpose.LOGIN, raw))
        self.assertTrue(OTP.consume(PHONE, OTP.Purpose.PHONE_CHANGE, raw, user_id=user.pk))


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

    @patch('auth_user.sms.urlopen')
    def test_shared_sender_accepts_custom_templates_and_parameters(self, urlopen):
        urlopen.return_value.__enter__.return_value.read.return_value = b'{"status": 1}'
        send_template(PHONE, 123, {'NAME': 'Sara', 'CREDIT': 200})

        request = urlopen.call_args.args[0]
        self.assertEqual(json.loads(request.data), {
            'mobile': '9121234567',
            'templateId': 123,
            'parameters': [{'name': 'NAME', 'value': 'Sara'}, {'name': 'CREDIT', 'value': '200'}],
        })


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
        self.assertFalse(login.data['user']['is_verified'])
        self.assertFalse(user.has_usable_password())
        self.assertFalse(OTP.objects.filter(phone_number=PHONE).exists())

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        user.first_name = 'Sara'
        user.last_name = 'Ahmadi'
        user.national_code = '0499370899'
        user.birth_date = date(1990, 1, 1)
        user.postal_code = '0123456789'
        user.address = 'Test address'
        user.verified_at = timezone.now()
        user.is_verified = True
        user.save()
        current_profile = self.client.get(reverse('profile'))
        self.assertEqual(current_profile.status_code, 200)
        self.assertEqual(current_profile.data['phone_number'], PHONE)
        self.assertEqual(current_profile.data['birth_date'], '1990-01-01')
        self.assertEqual(current_profile.data['postal_code'], '0123456789')
        self.assertEqual(current_profile.data['address'], 'Test address')
        self.assertIsNotNone(current_profile.data['verified_at'])
        self.assertNotIn('has_password', current_profile.data)  # no passwords in this project

        patch_profile = self.client.patch(reverse('profile'), {'first_name': 'Changed'}, format='json')
        self.assertEqual(patch_profile.status_code, 405)

    def test_otp_login_returns_existing_account(self):
        user = User.objects.create(username=PHONE)
        raw = OTP.issue(PHONE, OTP.Purpose.LOGIN)
        response = self.client.post(reverse('otp-login'), {'phone_number': PHONE, 'code': raw}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['user']['id'], user.pk)
        self.assertFalse(response.data['user']['is_verified'])

    def test_refresh_accepts_token_issued_by_otp_login(self):
        code = OTP.issue(PHONE, OTP.Purpose.LOGIN)
        login = self.client.post(
            reverse('otp-login'),
            {'phone_number': PHONE, 'code': code},
            format='json',
        )
        self.assertEqual(login.status_code, 200, login.content)

        refresh = self.client.post(
            reverse('token-refresh'),
            {'refresh': login.data['refresh']},
            format='json',
        )
        self.assertEqual(refresh.status_code, 200, refresh.content)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.data['access']}")
        self.assertEqual(self.client.get(reverse('profile')).status_code, 200)

    def test_password_routes_are_not_available(self):
        for path in ('/auth/token/', '/auth/otp/set-password/'):
            with self.subTest(path=path):
                self.assertEqual(self.client.post(path, {}, format='json').status_code, 404)

    def test_failed_sms_does_not_keep_the_code(self):
        with patch('auth_user.views.send_otp', side_effect=SMSError('failed')):
            response = self.client.post(
                reverse('otp-send'),
                {'phone_number': PHONE, 'purpose': OTP.Purpose.LOGIN},
                format='json',
            )
        self.assertEqual(response.status_code, 502)
        self.assertFalse(OTP.objects.filter(phone_number=PHONE).exists())

    def test_phone_change_otp_requires_authentication(self):
        response, code = self._send(OTP.Purpose.PHONE_CHANGE)
        self.assertEqual(response.status_code, 401)
        self.assertIsNone(code)
        self.assertFalse(OTP.objects.exists())

    def test_password_setup_is_not_an_otp_purpose(self):
        User.objects.create(username=PHONE)
        response, code = self._send('password_set')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('purpose', response.data)
        self.assertIsNone(code)
        self.assertFalse(OTP.objects.exists())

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


class PhoneChangeAPITests(TestCase):
    target = '09120000008'

    def setUp(self):
        self.user = User.objects.create(username=PHONE)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _issue(self):
        with patch('auth_user.views.send_otp') as send_otp:
            response = self.client.post(
                reverse('otp-send'),
                {'phone_number': self.target, 'purpose': OTP.Purpose.PHONE_CHANGE},
                format='json',
            )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(OTP.objects.get(phone_number=self.target).user_id, self.user.pk)
        return send_otp.call_args.args[1]

    def _change(self, code, phone=None):
        return self.client.put(
            reverse('phone-change'), {'phone_number': phone or self.target, 'code': code}, format='json',
        )

    def test_phone_change_confirmation_requires_authentication(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self._change('12345').status_code, 401)

    def test_jwt_from_otp_login_can_change_phone_with_new_number_otp(self):
        code = OTP.issue(PHONE, OTP.Purpose.LOGIN)
        self.client.force_authenticate(user=None)
        login = self.client.post(
            reverse('otp-login'), {'phone_number': PHONE, 'code': code}, format='json',
        )
        self.assertEqual(login.status_code, 200, login.content)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

        response = self._change(self._issue())

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(User.objects.get(pk=self.user.pk).username, self.target)

    def test_challenge_is_bound_to_account_and_target_number(self):
        code = self._issue()
        other_user = User.objects.create(username='09120000007')
        self.client.force_authenticate(other_user)
        self.assertEqual(self._change(code).status_code, 400)

        self.client.force_authenticate(self.user)
        self.assertEqual(self._change(code, phone='09120000009').status_code, 400)
        response = self._change(code)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.data['phone_number'], self.target)
        self.assertEqual(User.objects.get(pk=self.user.pk).username, self.target)
        self.assertFalse(OTP.objects.exists())

    @patch('auth_user.views.import_module')
    def test_verified_account_changes_number_after_shahkar_match(self, import_module):
        self.user.is_verified = True
        self.user.national_code = '0499370899'
        self.user.save()
        shahkar_matches = import_module.return_value.shahkar_matches
        shahkar_matches.return_value = True

        response = self._change(self._issue())

        self.assertEqual(response.status_code, 200, response.content)
        shahkar_matches.assert_called_once_with(self.target, self.user.national_code)
        self.assertEqual(response.data['phone_number'], self.target)
        self.assertTrue(response.data['is_verified'])

    @patch('auth_user.views.import_module')
    def test_shahkar_mismatch_and_unavailability_preserve_current_number(self, import_module):
        self.user.is_verified = True
        self.user.national_code = '0499370899'
        self.user.save()
        import_module.return_value.shahkar_matches.return_value = False
        self.assertEqual(self._change(self._issue()).status_code, 400)
        self.assertEqual(User.objects.get(pk=self.user.pk).username, PHONE)

        import_module.side_effect = ModuleNotFoundError('verification.finnotech')
        self.assertEqual(self._change(self._issue()).status_code, 503)
        self.assertEqual(User.objects.get(pk=self.user.pk).username, PHONE)

    @patch('auth_user.views.import_module')
    def test_number_claimed_during_shahkar_lookup_cannot_be_overwritten(self, import_module):
        self.user.is_verified = True
        self.user.national_code = '0499370899'
        self.user.save()

        def claim_phone(phone, _national_code):
            User.objects.create(username=phone)
            return True

        import_module.return_value.shahkar_matches.side_effect = claim_phone
        response = self._change(self._issue())

        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(User.objects.get(pk=self.user.pk).username, PHONE)
        self.assertEqual(User.objects.filter(username=self.target).count(), 1)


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


@override_settings(OTP_RESEND_SECONDS=0)  # no 60-second wait, to reach the daily limits
class OTPThrottleTests(TestCase):
    def send(self, phone, ip):
        with patch('auth_user.views.send_otp'):
            return APIClient().post(reverse('otp-send'), {'phone_number': phone, 'purpose': 'login'},
                                    format='json', REMOTE_ADDR=ip).status_code

    def test_each_number_gets_10_codes_a_day(self):
        codes = [self.send(PHONE, f'10.0.0.{i}') for i in range(10)]
        self.assertEqual(codes, [200] * 10)
        self.assertEqual(self.send('+98' + PHONE[1:], '10.0.0.99'), 429)  # same number, other spelling and IP
        self.assertEqual(self.send('09120000000', '10.0.0.99'), 200)  # other numbers are not affected

    def test_each_ip_gets_20_codes_an_hour(self):
        codes = [self.send(f'0912000{i:04d}', '10.0.0.1') for i in range(20)]
        self.assertEqual(codes, [200] * 20)
        self.assertEqual(self.send('09129999999', '10.0.0.1'), 429)  # a script texting many numbers
        self.assertEqual(self.send('09129999999', '10.0.0.2'), 200)
