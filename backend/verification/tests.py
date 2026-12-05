import tempfile
from datetime import date, timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from auth_user.models import User
from finance.models import BankRankCredit

from . import finnotech
from .models import IdentityProgress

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

    def test_credit_report_with_the_users_permission(self):
        report = {'creditScore': {'score': '675', 'risk': 'A2'}}
        answers = [
            (200, {'result': {'trackId': 't1'}, 'status': 'DONE'}),  # consent SMS sent
            (200, {'result': {'code': 'c1'}, 'status': 'DONE'}),  # the user's code is right
            (200, {'result': {'value': 'user-token', 'lifeTime': 864000000}}),  # their token
            (400, {}),  # a wrong code
            (200, {'assessmentId': 'a1'}), (400, {}),  # step 1; then mobile mismatch
            (200, {'status': 'IN_PROGRESS'}), (200, {'status': 'DONE', 'data': report}), (422, {}),  # step 2
        ]
        with patch.object(finnotech, '_call', side_effect=answers) as call:
            self.assertEqual(finnotech.credit_consent_start('09120000001'), 't1')
            self.assertEqual(finnotech.credit_consent_token('09120000001', '0012345679', '123', 't1'), ('user-token', 864000))
            self.assertIsNone(finnotech.credit_consent_token('09120000001', '0012345679', '999', 't1'))
            self.assertEqual(finnotech.credit_report_start('user-token', '0012345679', '09120000001'), 'a1')
            self.assertIsNone(finnotech.credit_report_start('user-token', '0012345679', '09120000002'))
            self.assertIsNone(finnotech.credit_report('user-token', 'a1'))  # still being prepared
            self.assertEqual(finnotech.credit_report('user-token', 'a1'), report)
            with self.assertRaises(finnotech.FinnotechError):
                finnotech.credit_report('user-token', 'a1')  # FAILED
        calls = call.call_args_list
        self.assertIn('/dev/v2/oauth2/authorize?', calls[0].args[0])
        self.assertIn('auth_type=SMS', calls[0].args[0])
        self.assertEqual(calls[1].kwargs['body'], {'mobile': '09120000001', 'otp': '123', 'nid': '0012345679', 'trackId': 't1'})
        self.assertEqual(calls[2].kwargs['body']['grant_type'], 'authorization_code')
        self.assertIn('/credit/v2/clients/keshthami/assessmentSubmit/json', calls[4].args[0])
        self.assertEqual(calls[4].kwargs['body'], {'nationalCode': '0012345679', 'mobileNumber': '09120000001'})
        self.assertIn('/assessmentInquiry?assessmentId=a1', calls[6].args[0])
        self.assertEqual(calls[6].kwargs['headers']['Authorization'], 'Bearer user-token')  # the user's own token

    def test_credit_report_as_pdf(self):
        done_pdf = {'status': 'DONE', 'outputType': 'pdf', 'fileName': 'report.pdf', 'contentBase64': 'JVBERi0='}
        with patch.object(finnotech, '_call', side_effect=[(200, {'assessmentId': 'p1'}), (200, done_pdf)]) as call:
            self.assertEqual(finnotech.credit_report_start('user-token', '0012345679', '09120000001', output='pdf'), 'p1')
            self.assertEqual(finnotech.credit_report('user-token', 'p1'), {'contentBase64': 'JVBERi0='})
        self.assertIn('/credit/v2/clients/keshthami/assessmentSubmit/pdf', call.call_args_list[0].args[0])
        no_file = {'status': 'DONE', 'outputType': 'pdf'}
        with patch.object(finnotech, '_call', return_value=(200, no_file)), self.assertRaises(finnotech.FinnotechError):
            finnotech.credit_report('user-token', 'p1')  # a 503 for the user, not a server error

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


class IdentityAPITests(TestCase):
    url = '/verification/identity/'
    body = {'national_code': '۰۰۱۲۳۴۵۶۷۹', 'postal_code': '1234567890', 'birth_date': '۱۳۷۳/۰۱/۲۵'}

    def setUp(self):
        cache.clear()  # throttle counts live in the cache
        self.user = User.objects.create(username='09120000001')
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def post(self, shahkar=True, name=('Ali', 'Ahmadi'), address='Tehran, Azadi St.', body=None):
        with patch.object(finnotech, 'shahkar_matches', return_value=shahkar) as shahkar_call, \
                patch.object(finnotech, 'legal_name', return_value=name) as name_call, \
                patch.object(finnotech, 'postal_address', return_value=address):
            r = self.client.post(self.url, body or self.body, format='json')
        self.calls = shahkar_call, name_call
        return r

    def assert_unchanged(self):
        self.user.refresh_from_db()
        self.assertEqual((self.user.is_verified, self.user.national_code, self.user.birth_date), (False, None, None))

    def test_success_saves_identity(self):
        with patch.object(finnotech, 'credit_report_start') as credit:
            r = self.post()
        credit.assert_not_called()  # the credit report belongs to the bank plan
        self.assertEqual((r.status_code, r.data['is_verified']), (200, True))
        self.calls[0].assert_called_once_with('09120000001', '0012345679')  # the account's own mobile
        self.calls[1].assert_called_once_with('0012345679', '1373/01/25')  # Jalali for Finnotech
        self.user.refresh_from_db()
        u = self.user
        self.assertEqual((u.national_code, u.postal_code, u.first_name, u.last_name, u.address),
                         ('0012345679', '1234567890', 'Ali', 'Ahmadi', 'Tehran, Azadi St.'))
        self.assertEqual(u.birth_date, date(1994, 4, 14))  # stored in Gregorian
        self.assertIsNotNone(u.verified_at)

    def test_failed_checks_leave_the_profile_unverified(self):
        for kwargs, stage, code in (
            ({'shahkar': False}, 'shahkar', 'mobile_national_code_mismatch'),
            ({'name': None}, 'identity', 'identity_not_found'),
            ({'address': None}, 'postal_address', 'postal_address_not_found'),
        ):
            r = self.post(**kwargs)
            self.assertEqual((r.status_code, r.data['stage'], r.data['code']), (400, stage, code))
            self.assertTrue(r.data['detail'])
            self.assert_unchanged()

    def test_provider_failure_identifies_the_stage_and_resumes(self):
        for stage, answers in (
            ('shahkar', []),
            ('identity', [TOKEN, done({'isValid': True})]),
            ('postal_address', [TOKEN, done({'firstName': 'Ali', 'lastName': 'Ahmadi'})]),
        ):
            with self.subTest(stage=stage):
                cache.clear()
                with patch.object(finnotech, '_call', side_effect=[*answers, (503, {})]) as call:
                    r = self.client.post(self.url, self.body, format='json')
                self.assertEqual((r.status_code, r.data['stage'], r.data['code']), (503, stage, 'provider_unavailable'))
                self.assertTrue(r.data['detail'])
                self.assert_unchanged()
                self.assertEqual(call.call_count, len(answers) + 1)

        with patch.object(finnotech, '_call', side_effect=[TOKEN, done({'address': 'Tehran, Azadi St.'})]) as call:
            r = self.client.post(self.url, {**self.body, 'national_code': '0012345679'}, format='json')
        self.assertEqual((r.status_code, r.data['is_verified']), (200, True))
        self.assertEqual(call.call_count, 2)
        self.assertIn('/postalCode?', call.call_args.args[0])
        self.assertFalse(IdentityProgress.objects.filter(user=self.user).exists())

    def test_retry_rechecks_a_corrected_birth_date(self):
        self.assertEqual(self.post(address=None).status_code, 400)

        r = self.post(body={**self.body, 'birth_date': '1373/01/26'}, name=('Sara', 'Ahmadi'))

        self.assertEqual((r.status_code, r.data['first_name']), (200, 'Sara'))
        self.calls[0].assert_not_called()
        self.calls[1].assert_called_once_with('0012345679', '1373/01/26')

    def test_retry_rechecks_the_current_mobile(self):
        self.assertEqual(self.post(address=None).status_code, 400)
        self.user.username = '09120000002'
        self.user.save(update_fields=['username'])

        self.assertEqual(self.post().status_code, 200)
        self.calls[0].assert_called_once_with('09120000002', '0012345679')
        self.calls[1].assert_not_called()

    def test_retry_rechecks_expired_results(self):
        with patch('verification.identity.timezone.now', return_value=timezone.now() - timedelta(hours=25)):
            self.assertEqual(self.post(address=None).status_code, 400)

        self.assertEqual(self.post().status_code, 200)
        self.calls[0].assert_called_once()
        self.calls[1].assert_called_once()

    def test_bad_input(self):
        for field, value in (('national_code', '0012345678'), ('postal_code', '123'), ('birth_date', '1373-01-25'),
                             ('birth_date', '1373/13/01')):
            r = self.post(body={**self.body, field: value})
            self.assertEqual(r.status_code, 400, value)
            self.assertIn(field, r.data)

    def test_national_code_of_another_account(self):
        User.objects.create(username='09120000002', national_code='0012345679')
        self.assertEqual(self.post().status_code, 400)
        self.assert_unchanged()

    def test_already_verified(self):
        self.user.is_verified = True
        self.user.save()
        with patch.object(finnotech, 'shahkar_matches') as shahkar:
            self.assertEqual(self.client.post(self.url, self.body, format='json').status_code, 400)
        shahkar.assert_not_called()  # no paid call

    def test_attempts_are_limited(self):
        for _ in range(10):
            self.post(shahkar=False)
        self.assertEqual(self.post().status_code, 429)
        self.assert_unchanged()

    def test_login_required(self):
        self.assertEqual(APIClient().post(self.url, self.body, format='json').status_code, 401)



class CreditReportAPITests(TestCase):
    report = {'creditScore': {'score': '675', 'risk': 'A2'}}

    def setUp(self):
        self.user = User.objects.create(username='09120000001', is_verified=True, national_code='0012345679')
        self.plan = BankRankCredit.objects.create(user=self.user, bank_rank='A')
        self.url = f'/verification/credit-report/{self.plan.id}/'
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def call(self, method, url=None, body=None, **fakes):
        """Run one request with fake Finnotech functions, e.g. credit_report=dict(return_value=...)."""
        patches = [patch.object(finnotech, name, **answer) for name, answer in fakes.items()]
        self.fakes = {name: p.start() for name, p in zip(fakes, patches)}
        try:
            r = getattr(self.client, method)(url or self.url, body, format='json')
        finally:
            for p in patches:
                p.stop()
        self.plan.refresh_from_db()
        return r

    def consent(self):
        return self.call('post', self.url + 'consent/', credit_consent_start={'return_value': 't1'})

    def ask(self, otp='123', token=('user-token', 864000), assessment_id='a1', **body):
        return self.call('post', body={'otp': otp, **body}, credit_consent_token={'return_value': token},
                         credit_report_start={'return_value': assessment_id})

    def test_full_flow(self):
        r = self.consent()
        self.assertEqual(r.status_code, 202)
        self.fakes['credit_consent_start'].assert_called_once_with('09120000001')
        r = self.ask()
        self.fakes['credit_consent_token'].assert_called_once_with('09120000001', '0012345679', '123', 't1')
        self.fakes['credit_report_start'].assert_called_once_with('user-token', '0012345679', '09120000001', 'json')
        self.assertEqual((r.status_code, self.plan.credit_assessment_id, r.data['credit_report']), (202, 'a1', None))
        self.assertEqual(self.call('get', credit_report={'return_value': None}).status_code, 202)  # being prepared
        self.fakes['credit_report'].assert_called_once_with('user-token', 'a1')
        r = self.call('get', credit_report={'return_value': self.report})
        self.assertEqual((r.status_code, r.data['credit_report'], self.plan.credit_report), (200, self.report, self.report))
        r = self.call('get', credit_report={})
        self.assertEqual(r.status_code, 200)  # saved: no new call
        self.fakes['credit_report'].assert_not_called()

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_pdf_report_is_saved_as_a_private_file(self):
        self.consent()
        self.ask(output='pdf')
        self.fakes['credit_report_start'].assert_called_once_with('user-token', '0012345679', '09120000001', 'pdf')
        def admin_approves_meanwhile(*args):
            BankRankCredit.objects.filter(pk=self.plan.pk).update(status='approved', credit_amount=1)
            return {'contentBase64': 'JVBERi0xLjcK'}  # base64 of the first bytes of a PDF
        r = self.call('get', credit_report={'side_effect': admin_approves_meanwhile})
        self.assertEqual((r.status_code, r.data['credit_report']), (200, None))
        self.assertTrue(r.data['credit_report_pdf'])
        self.assertEqual(self.plan.credit_report_pdf.read(), b'%PDF-1.7\n')
        self.assertEqual(self.plan.status, 'approved')  # saving the file kept the admin's change
        url = r.data['credit_report_pdf'].split('testserver')[-1]
        self.assertEqual(self.client.get(url).status_code, 200)  # the owner can download it
        self.client.force_authenticate(User.objects.create(username='09120000002'))
        self.assertEqual(self.client.get(url).status_code, 404)  # others cannot

    def test_code_without_consent_or_wrong(self):
        r = self.ask()
        self.assertEqual((r.status_code, r.data['code']), (400, 'consent_required'))
        self.fakes['credit_consent_token'].assert_not_called()
        self.consent()
        r = self.ask(token=None)
        self.assertEqual((r.status_code, r.data['code']), (400, 'wrong_code'))
        self.fakes['credit_report_start'].assert_not_called()
        self.assertEqual(self.ask().status_code, 202)  # the right code still works

    def test_only_once_per_plan(self):
        self.consent()
        self.assertEqual(self.ask().status_code, 202)
        for r in (self.consent(), self.ask()):
            self.assertEqual((r.status_code, r.data['code']), (400, 'already_requested'))
        self.fakes['credit_consent_token'].assert_not_called()  # no SMS, no paid call
        other = BankRankCredit.objects.create(user=self.user, bank_rank='B')
        r = self.call('post', f'/verification/credit-report/{other.id}/consent/', credit_consent_start={'return_value': 't2'})
        self.assertEqual(r.status_code, 202)  # another bank plan gets its own report

    def test_ask_again_after_the_permission_expired(self):
        self.consent()
        self.ask()
        cache.clear()  # the user's token expired before the report came
        r = self.call('get', credit_report={})
        self.assertEqual((r.status_code, r.data['code']), (400, 'consent_required'))
        self.assertEqual(self.consent().status_code, 202)  # so they can ask again
        r = self.ask(assessment_id='a2')
        self.assertEqual((r.status_code, self.plan.credit_assessment_id), (202, 'a2'))
        self.assertEqual(self.call('get', credit_report={'return_value': self.report}).status_code, 200)
        self.assertEqual(self.consent().data['code'], 'already_requested')  # saved: never again

    def test_mobile_mismatch(self):
        self.consent()
        r = self.ask(assessment_id=None)
        self.assertEqual((r.status_code, r.data['code'], self.plan.credit_assessment_id),
                         (400, 'mobile_national_code_mismatch', ''))

    def test_poll_before_asking(self):
        r = self.call('get', credit_report={})
        self.assertEqual((r.status_code, r.data['code']), (400, 'not_requested'))
        self.fakes['credit_report'].assert_not_called()

    def test_provider_failure(self):
        r = self.call('post', self.url + 'consent/', credit_consent_start={'side_effect': finnotech.FinnotechError})
        self.assertEqual((r.status_code, r.data['code']), (503, 'provider_unavailable'))

    def test_only_own_pending_plan_and_no_paid_call_otherwise(self):
        other = BankRankCredit.objects.create(user=User.objects.create(username='09120000002'), bank_rank='B')
        url = f'/verification/credit-report/{other.id}/'
        r = self.call('post', url + 'consent/', credit_consent_start={})
        self.assertEqual(r.status_code, 404)  # not mine
        self.fakes['credit_consent_start'].assert_not_called()
        self.assertEqual(self.call('get', url, credit_report={}).status_code, 404)
        BankRankCredit.objects.filter(pk=self.plan.pk).update(status='approved', credit_amount=1)
        self.assertEqual(self.consent().status_code, 400)  # decided
        self.fakes['credit_consent_start'].assert_not_called()

    def test_sms_limited_per_day(self):
        for _ in range(10):
            self.assertEqual(self.consent().status_code, 202)
        self.assertEqual(self.consent().status_code, 429)
        self.fakes['credit_consent_start'].assert_not_called()

    def test_verified_account_required(self):
        self.user.is_verified = False
        self.user.save()
        self.assertEqual(self.consent().status_code, 403)
