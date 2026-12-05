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

    def test_credit_report_two_steps(self):
        report = {'creditScore': {'score': '675', 'risk': 'A2'}}
        answers = [
            TOKEN, (200, {'assessmentId': 'a1'}), (400, {}),  # step 1 (json); then mobile mismatch
            TOKEN, (200, {'status': 'IN_PROGRESS'}), (200, {'status': 'DONE', 'data': report}),  # step 2
            (422, {}),  # FAILED
        ]
        with patch.object(finnotech, '_call', side_effect=answers) as call:
            self.assertEqual(finnotech.credit_report_start('0012345679', '09120000001'), 'a1')
            self.assertIsNone(finnotech.credit_report_start('0012345679', '09120000002'))
            self.assertIsNone(finnotech.credit_report('a1'))  # still being prepared
            self.assertEqual(finnotech.credit_report('a1'), report)
            with self.assertRaises(finnotech.CreditReportFailed):
                finnotech.credit_report('a1')
        calls = call.call_args_list
        self.assertIn('/credit/v2/clients/keshthami/ccAssessmentSubmit/json', calls[1].args[0])
        self.assertEqual((calls[1].kwargs['method'], calls[1].kwargs['body']),
                         ('POST', {'nationalCode': '0012345679', 'mobileNumber': '09120000001'}))
        self.assertIn('/ccAssessmentInquiry?assessmentId=a1', calls[4].args[0])
        scopes = [c.kwargs['body']['scopes'] for c in calls if 'oauth2' in c.args[0]]  # our app's own tokens
        self.assertEqual(scopes, ['credit:cc-assessment-submit-json:post', 'credit:cc-assessment-inquiry:get'])

    def test_credit_report_as_pdf(self):
        done_pdf = {'status': 'DONE', 'outputType': 'pdf', 'contentBase64': 'JVBERi0='}
        with patch.object(finnotech, '_call', side_effect=[TOKEN, (200, {'assessmentId': 'p1'}), TOKEN, (200, done_pdf)]) as call:
            self.assertEqual(finnotech.credit_report_start('0012345679', '09120000001', 'pdf'), 'p1')
            self.assertEqual(finnotech.credit_report('p1'), b'%PDF-')  # the file's bytes
        self.assertIn('/ccAssessmentSubmit/pdf', call.call_args_list[1].args[0])
        self.assertEqual(call.call_args_list[0].kwargs['body']['scopes'], 'credit:cc-assessment-submit-pdf:post')
        with patch.object(finnotech, '_call', return_value=(200, {'status': 'DONE', 'outputType': 'pdf'})):
            with self.assertRaises(finnotech.FinnotechError):
                finnotech.credit_report('p1')  # no file: a 503 for the user, not a server error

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

    def call(self, method, url=None, body=None, **answer):
        """One request; POST fakes credit_report_start and GET fakes credit_report with `answer`."""
        name = 'credit_report_start' if method == 'post' else 'credit_report'
        with patch.object(finnotech, name, **answer) as fake:
            r = getattr(self.client, method)(url or self.url, body, format='json')
        self.fake = fake
        self.plan.refresh_from_db()
        return r

    def test_ask_then_get_when_ready(self):
        r = self.call('post', return_value='a1')
        self.fake.assert_called_once_with('0012345679', '09120000001', 'json')
        self.assertEqual((r.status_code, self.plan.credit_assessment_id, r.data['credit_report']), (202, 'a1', None))
        self.assertEqual(self.call('get', return_value=None).status_code, 202)  # being prepared
        self.fake.assert_called_once_with('a1')
        r = self.call('get', return_value=self.report)
        self.assertEqual((r.status_code, r.data['credit_report'], self.plan.credit_report), (200, self.report, self.report))
        self.assertEqual(self.call('get').status_code, 200)  # saved: no new call
        self.fake.assert_not_called()

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_pdf_report_is_saved_as_a_private_file(self):
        self.call('post', body={'output': 'pdf'}, return_value='p1')
        self.fake.assert_called_once_with('0012345679', '09120000001', 'pdf')
        r = self.call('get', return_value=b'%PDF-1.7')
        self.assertEqual((r.status_code, r.data['credit_report']), (200, None))
        self.assertEqual(self.plan.credit_report_pdf.read(), b'%PDF-1.7')
        url = r.data['credit_report_pdf'].split('testserver')[-1]
        self.assertEqual(self.client.get(url).status_code, 200)  # the owner can download it
        self.client.force_authenticate(User.objects.create(username='09120000002'))
        self.assertEqual(self.client.get(url).status_code, 404)  # others cannot

    def test_only_once_per_plan(self):
        self.call('post', return_value='a1')
        r = self.call('post', return_value='a2')
        self.assertEqual((r.status_code, r.data['code']), (400, 'already_requested'))
        self.fake.assert_not_called()  # no second paid call
        other = BankRankCredit.objects.create(user=self.user, bank_rank='B')
        self.assertEqual(self.call('post', f'/verification/credit-report/{other.id}/', return_value='a3').status_code, 202)

    def test_failed_report_can_be_asked_again(self):
        self.call('post', return_value='a1')
        r = self.call('get', side_effect=finnotech.CreditReportFailed)
        self.assertEqual((r.status_code, r.data['code'], self.plan.credit_assessment_id), (400, 'report_failed', ''))
        self.assertEqual(self.call('post', return_value='a2').status_code, 202)

    def test_mobile_mismatch(self):
        r = self.call('post', return_value=None)
        self.assertEqual((r.status_code, r.data['code'], self.plan.credit_assessment_id),
                         (400, 'mobile_national_code_mismatch', ''))

    def test_get_before_asking(self):
        r = self.call('get')
        self.assertEqual((r.status_code, r.data['code']), (400, 'not_requested'))
        self.fake.assert_not_called()

    def test_provider_unavailable(self):
        r = self.call('post', side_effect=finnotech.FinnotechError)
        self.assertEqual((r.status_code, r.data['code'], self.plan.credit_assessment_id), (503, 'provider_unavailable', ''))

    def test_only_own_pending_plan_and_no_paid_call_otherwise(self):
        other = BankRankCredit.objects.create(user=User.objects.create(username='09120000002'), bank_rank='B')
        url = f'/verification/credit-report/{other.id}/'
        self.assertEqual(self.call('post', url).status_code, 404)  # not mine
        self.fake.assert_not_called()
        self.assertEqual(self.call('get', url).status_code, 404)
        BankRankCredit.objects.filter(pk=self.plan.pk).update(status='approved', credit_amount=1)
        self.assertEqual(self.call('post').status_code, 400)  # decided
        self.fake.assert_not_called()

    def test_limited_per_day(self):
        for i in range(10):
            BankRankCredit.objects.filter(pk=self.plan.pk).update(credit_assessment_id='')
            self.assertEqual(self.call('post', return_value=f'a{i}').status_code, 202)
        self.assertEqual(self.call('post', return_value='a10').status_code, 429)
        self.fake.assert_not_called()

    def test_verified_account_required(self):
        self.user.is_verified = False
        self.user.save()
        self.assertEqual(self.call('post').status_code, 403)
