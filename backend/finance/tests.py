import tempfile
from unittest.mock import patch
from datetime import date, timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from auth_user.models import User

from shop.models import Transaction
from verification import finnotech

from .models import BankRankCredit, CooperativeCultivationCredit, Document, InvestmentCredit, Payment, available_credit


class FinanceAPITests(TestCase):
    def setUp(self):
        self.farmer = User.objects.create(username='09120000001', is_verified=True)
        self.admin = User.objects.create(username='09120000002', is_admin=True)
        self.client = APIClient()

    def login(self, user):
        self.client.force_authenticate(user)

    def create_investment(self):
        self.login(self.farmer)
        body = {'principal_amount': 1000000, 'duration_months': 12, 'monthly_profit_percent': 2,
                'status': 'approved', 'credit_amount': 999}  # last two must be ignored
        return self.client.post('/finance/plans/investment/', body, format='json')

    def test_farmer_creates_plan_but_cannot_set_admin_fields(self):
        r = self.create_investment()
        self.assertEqual(r.status_code, 201)
        plan = InvestmentCredit.objects.get()
        self.assertEqual((plan.user, plan.status, plan.credit_amount), (self.farmer, 'pending', None))

    def test_bank_plan_is_submitted_without_credit_report(self):
        self.login(self.farmer)
        with patch.object(finnotech, 'credit_report_start') as credit:
            r = self.client.post('/finance/plans/bank/', {'bank_rank': 'A'}, format='json')
        credit.assert_not_called()  # the credit report is a separate call in the verification app
        self.assertEqual((r.status_code, r.data['credit_report']), (201, None))

    def test_invalid_values_are_rejected(self):
        self.login(self.farmer)
        bad = [
            ('investment', {'principal_amount': -5, 'duration_months': 12, 'monthly_profit_percent': 2}),
            ('investment', {'principal_amount': 100, 'duration_months': 0, 'monthly_profit_percent': 2}),
            ('cooperative', {'crop_name': 'x', 'land_address': 'x', 'land_area': 0, 'harvest_share_percent': 20}),
            ('cooperative', {'crop_name': 'x', 'land_address': 'x', 'land_area': 2, 'harvest_share_percent': 150}),
            ('product', {'crop_name': 'x', 'land_address': 'x', 'land_area': 2, 'quantity': -1, 'unit': 'kg'}),
        ]
        for kind, body in bad:
            self.assertEqual(self.client.post(f'/finance/plans/{kind}/', body, format='json').status_code, 400, body)

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_only_images_and_pdf_up_to_5mb(self):
        plan = BankRankCredit.objects.create(user=self.farmer, bank_rank='A')
        self.login(self.farmer)
        url = f'/finance/plans/bank/{plan.id}/documents/'
        exe = SimpleUploadedFile('virus.exe', b'x')
        big = SimpleUploadedFile('big.jpg', b'x' * (5 * 1024 * 1024 + 1))
        self.assertEqual(self.client.post(url, {'document_type': 'cheque', 'file': exe}).status_code, 400)
        self.assertEqual(self.client.post(url, {'document_type': 'cheque', 'file': big}).status_code, 400)
        r = self.client.post('/finance/plans/bank/', {'bank_rank': 'A', 'national_id_card_image': exe})
        self.assertEqual(r.status_code, 400)

    def test_admin_credit_must_be_positive(self):
        self.create_investment()
        self.login(self.admin)
        url = f'/finance/admin/plans/investment/{InvestmentCredit.objects.get().id}/'
        self.assertEqual(self.client.patch(url, {'credit_amount': -100}, format='json').status_code, 400)

    def test_farmer_edits_own_plan_only_while_pending(self):
        self.create_investment()
        plan = InvestmentCredit.objects.get()
        url = f'/finance/plans/investment/{plan.id}/'
        r = self.client.patch(url, {'duration_months': 24, 'status': 'approved'}, format='json')
        self.assertEqual((r.status_code, r.data['duration_months'], r.data['status']), (200, 24, 'pending'))
        self.assertEqual(self.client.put(url, {}, format='json').status_code, 405)  # only PATCH
        self.login(User.objects.create(username='09120000003', is_verified=True))
        self.assertEqual(self.client.patch(url, {'duration_months': 1}, format='json').status_code, 404)  # not mine
        InvestmentCredit.objects.filter(pk=plan.pk).update(status='approved', credit_amount=100)
        self.login(self.farmer)
        self.assertEqual(self.client.patch(url, {'duration_months': 1}, format='json').status_code, 400)  # approved

    def test_admin_sees_a_bank_plan_only_after_its_credit_report(self):
        plan = BankRankCredit.objects.create(user=self.farmer, bank_rank='A')
        self.login(self.admin)
        url = f'/finance/admin/plans/bank/{plan.id}/'
        self.assertEqual(self.client.get('/finance/admin/plans/bank/').data['results'], [])  # report not ready yet
        self.assertEqual(self.client.patch(url, {'status': 'rejected'}, format='json').status_code, 404)
        BankRankCredit.objects.filter(pk=plan.pk).update(credit_report_pdf='finance/report.pdf')  # PDF also counts
        self.assertEqual(self.client.get('/finance/admin/plans/bank/').data['count'], 1)
        self.assertEqual(self.client.patch(url, {'status': 'rejected'}, format='json').status_code, 200)

    def test_bank_and_investment_can_be_rejected_with_missing_documents(self):
        plan = BankRankCredit.objects.create(user=self.farmer, bank_rank='A', credit_report={'creditScore': {}})
        self.login(self.admin)
        url = f'/finance/admin/plans/bank/{plan.id}/'
        body = {'status': 'rejected', 'missing_documents': ['national ID card', 'cheque']}
        r = self.client.patch(url, body, format='json')
        self.assertEqual((r.status_code, r.data['status']), (200, 'rejected'))
        self.assertNotIn('missing_documents', r.data)  # not stored, not returned
        self.assertEqual(self.client.patch(url, {'status': 'approved', 'credit_amount': 1}, format='json').status_code, 400)
        bad = {'status': 'rejected', 'missing_documents': 'not a list'}
        inv = InvestmentCredit.objects.create(user=self.farmer, principal_amount=1, duration_months=1, monthly_profit_percent=1)
        self.assertEqual(self.client.patch(f'/finance/admin/plans/investment/{inv.id}/', bad, format='json').status_code, 400)

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_farmer_edits_and_deletes_documents_while_pending(self):
        plan = BankRankCredit.objects.create(user=self.farmer, bank_rank='A')
        doc = Document.objects.create(bank_rank_credit=plan, document_type='cheque', document_number='1')
        url = f'/finance/plans/bank/{plan.id}/documents/{doc.id}/'
        self.login(User.objects.create(username='09120000003', is_verified=True))
        self.assertEqual(self.client.delete(url).status_code, 404)  # not mine
        self.login(self.farmer)
        r = self.client.patch(url, {'document_number': '2', 'file': SimpleUploadedFile('d.pdf', b'pdf')})
        self.assertEqual((r.status_code, r.data['document_number']), (200, '2'))
        self.assertEqual(self.client.patch(url, {'document_type': 'property_deed'}).data['document_type'], 'property_deed')
        self.assertEqual(self.client.put(url, {}).status_code, 405)  # only PATCH
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(Document.objects.exists())
        doc = Document.objects.create(bank_rank_credit=plan, document_type='cheque')
        BankRankCredit.objects.filter(pk=plan.pk).update(status='approved', credit_amount=10)
        url = f'/finance/plans/bank/{plan.id}/documents/{doc.id}/'
        self.assertEqual(self.client.patch(url, {'document_number': '3'}).status_code, 400)  # decided
        self.assertEqual(self.client.delete(url).status_code, 400)

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_documents_only_while_pending(self):
        plan = BankRankCredit.objects.create(user=self.farmer, bank_rank='A', status='approved', credit_amount=10)
        self.login(self.farmer)
        r = self.client.post(f'/finance/plans/bank/{plan.id}/documents/',
                             {'document_type': 'cheque', 'file': SimpleUploadedFile('c.jpg', b'img')})
        self.assertEqual(r.status_code, 400)

    def test_unverified_user_is_blocked(self):
        self.farmer.is_verified = False
        self.farmer.save()
        self.assertEqual(self.create_investment().status_code, 403)

    def test_unknown_plan_type(self):
        self.login(self.farmer)
        self.assertEqual(self.client.post('/finance/plans/car/', {}, format='json').status_code, 404)

    def test_my_plans_shows_only_mine(self):
        self.create_investment()
        other = User.objects.create(username='09120000003', is_verified=True)
        InvestmentCredit.objects.create(user=other, principal_amount=1, duration_months=1, monthly_profit_percent=1)
        self.login(self.farmer)
        self.assertEqual(len(self.client.get('/finance/plans/').data['investment']), 1)

    def test_bank_document_only_on_own_plan(self):
        plan = BankRankCredit.objects.create(user=self.farmer, bank_rank='A')
        self.login(self.farmer)
        url = f'/finance/plans/bank/{plan.id}/documents/'
        self.assertEqual(self.client.post(url, {'document_type': 'cheque', 'document_number': '123'}).status_code, 201)
        self.assertEqual(self.client.get('/finance/plans/').data['bank'][0]['documents'][0]['document_number'], '123')
        self.login(User.objects.create(username='09120000004', is_verified=True))
        self.assertEqual(self.client.post(url, {'document_type': 'cheque'}).status_code, 404)

    def test_admin_approval_sets_credit_only(self):
        self.create_investment()
        plan = InvestmentCredit.objects.get()
        self.login(self.admin)
        url = f'/finance/admin/plans/investment/{plan.id}/'
        self.assertEqual(self.client.patch(url, {'status': 'approved'}, format='json').status_code, 400)  # no credit
        r = self.client.patch(url, {'status': 'approved', 'credit_amount': 1200}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(Payment.objects.count(), 0)  # payments come from shop purchases
        self.login(self.farmer)
        self.assertEqual(self.client.get('/finance/summary/').data['available_credit'], 1200)

    def create_payment(self):
        """A shop-style purchase: 1200 credit spent in 3 installments."""
        InvestmentCredit.objects.create(user=self.farmer, principal_amount=1, duration_months=1,
                                        monthly_profit_percent=1, status='approved', credit_amount=1200)
        Payment.objects.create(user=self.farmer, total_credit_amount=1200, start_date=date(2026, 12, 1), installment_count=3)
        self.login(self.admin)

    def test_credit_cannot_go_below_spent(self):
        self.create_payment()  # 1200 credit, all 1200 spent
        url = f'/finance/admin/plans/investment/{InvestmentCredit.objects.get().id}/'
        self.assertEqual(self.client.patch(url, {'credit_amount': 1000}, format='json').status_code, 400)
        self.assertEqual(InvestmentCredit.objects.get().credit_amount, 1200)  # unchanged
        self.assertEqual(self.client.patch(url, {'credit_amount': 1500}, format='json').status_code, 200)

    def test_admin_plan_list_is_paginated_per_type(self):
        for _ in range(51):
            InvestmentCredit.objects.create(user=self.farmer, principal_amount=1000, duration_months=12,
                                            monthly_profit_percent=1)
        self.login(self.admin)
        first = self.client.get('/finance/admin/plans/investment/')
        self.assertEqual((first.data['count'], len(first.data['results'])), (51, 50))
        self.assertEqual(len(self.client.get(first.data['next']).data['results']), 1)
        self.assertEqual(self.client.get('/finance/admin/plans/cooperative/').data['count'], 0)
        self.assertEqual(self.client.get('/finance/admin/plans/unknown/').status_code, 404)

    def test_bad_user_filter_gives_400(self):
        self.login(self.admin)
        for url in ['/finance/admin/plans/bank/', '/finance/admin/payments/', '/finance/admin/installments/']:
            self.assertEqual(self.client.get(url + '?user=abc').status_code, 400)
            self.assertEqual(self.client.get(url + f'?user={self.farmer.id}').status_code, 200)

    def test_cooperative_needs_inspection_before_approval(self):
        plan = CooperativeCultivationCredit.objects.create(user=self.farmer, crop_name='wheat', land_address='x', land_area=2)
        self.login(self.admin)
        url = f'/finance/admin/plans/cooperative/{plan.id}/'
        approve = {'status': 'approved', 'credit_amount': 100}
        self.assertEqual(self.client.patch(url, approve, format='json').status_code, 400)  # no inspection yet
        r = self.client.patch(url, {'status': 'inspected', 'harvest_share_percent': 30}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(self.client.patch(url, approve, format='json').status_code, 200)

    def test_rejected_and_wrong_statuses_are_blocked(self):
        plan = CooperativeCultivationCredit.objects.create(user=self.farmer, crop_name='wheat', land_address='x', land_area=2)
        self.login(self.admin)
        url = f'/finance/admin/plans/cooperative/{plan.id}/'
        self.assertEqual(self.client.patch(url, {'status': 'rejected'}, format='json').status_code, 200)
        self.assertEqual(self.client.patch(url, {'status': 'inspected'}, format='json').status_code, 400)  # rejected is final
        self.create_investment()
        self.login(self.admin)
        url = f'/finance/admin/plans/investment/{InvestmentCredit.objects.get().id}/'
        self.assertEqual(self.client.patch(url, {'status': 'inspected'}, format='json').status_code, 400)  # investment has 2 steps

    def test_admin_lists_and_updates_installments(self):
        self.create_payment()
        r = self.client.get(f'/finance/admin/installments/?user={self.farmer.id}')
        self.assertEqual(r.data['count'], 3)
        r = self.client.patch(f'/finance/admin/installments/{r.data["results"][0]["id"]}/', {'status': 'paid'}, format='json')
        self.assertEqual(r.data['status'], 'paid')
        self.assertEqual(self.client.get('/finance/admin/payments/').data['count'], 1)
        r = self.client.patch(f'/finance/admin/installments/{r.data["id"]}/', {'status': 'overdue'}, format='json')
        self.assertEqual(r.status_code, 400)  # overdue is computed, not set

    def test_summary_shows_purchases_paid_and_remaining(self):
        self.create_payment()
        payment = Payment.objects.get()
        Transaction.objects.create(payment=payment, items=[{'name': 'fertilizer', 'quantity': 2}])
        payment.installments.filter(pk=payment.installments.first().pk).update(status='paid')
        self.login(User.objects.create(username='09120000003', is_verified=True))
        self.assertEqual(self.client.get('/finance/summary/').data['payments'], [])  # not mine
        self.login(self.farmer)
        data = self.client.get('/finance/summary/').data
        self.assertEqual((data['available_credit'], data['remaining_debt']), (0, 800))
        p = data['payments'][0]
        self.assertEqual((p['paid'], p['remaining'], p['items'][0]['name']), (400, 800, 'fertilizer'))
        self.assertEqual(len(p['installments']), 3)

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_uploaded_file_only_for_owner_and_admin(self):
        plan = BankRankCredit.objects.create(user=self.farmer, bank_rank='A')
        self.login(self.farmer)
        r = self.client.post(f'/finance/plans/bank/{plan.id}/documents/',
                             {'document_type': 'cheque', 'file': SimpleUploadedFile('c.jpg', b'img')})
        link = r.data['file'].replace('http://testserver', '')
        self.assertEqual(b''.join(self.client.get(link).streaming_content), b'img')  # owner
        self.login(self.admin)
        self.assertEqual(self.client.get(link).status_code, 200)  # admin
        self.login(User.objects.create(username='09120000003', is_verified=True))
        self.assertEqual(self.client.get(link).status_code, 404)  # someone else

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_bank_identity_files_can_be_downloaded(self):
        self.login(self.farmer)
        body = {'bank_rank': 'A', 'national_id_card_image': SimpleUploadedFile('id.jpg', b'img')}
        link = self.client.post('/finance/plans/bank/', body).data['national_id_card_image']
        self.assertEqual(self.client.get(link.replace('http://testserver', '')).status_code, 200)

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_investment_plan_has_no_identity_images(self):
        self.login(self.farmer)
        body = {'principal_amount': 1000, 'duration_months': 12, 'monthly_profit_percent': 2,
                'national_id_card_image': SimpleUploadedFile('id.jpg', b'img')}
        r = self.client.post('/finance/plans/investment/', body)
        self.assertEqual(r.status_code, 201)
        self.assertNotIn('national_id_card_image', r.data)
        self.assertNotIn('birth_certificate_image', r.data)

    def test_payment_completes_when_all_installments_paid(self):
        self.create_payment()
        ids = list(Payment.objects.get().installments.values_list('id', flat=True))
        for i in ids:
            self.client.patch(f'/finance/admin/installments/{i}/', {'status': 'paid'}, format='json')
            expected = 'completed' if i == ids[-1] else 'active'
            self.assertEqual(Payment.objects.get().status, expected)

    def test_past_unpaid_installment_shows_overdue(self):
        self.create_payment()
        Payment.objects.get().installments.update(due_date=date.today() - timedelta(days=1))
        r = self.client.get('/finance/admin/installments/')
        self.assertEqual({i['status'] for i in r.data['results']}, {'overdue'})

    def test_available_credit_is_one_query(self):
        self.create_payment()  # 1200 approved, 1200 spent
        CooperativeCultivationCredit.objects.create(user=self.farmer, crop_name='x', land_address='x', land_area=1,
                                                    status='approved', credit_amount=300)
        with self.assertNumQueries(1):
            self.assertEqual(available_credit(self.farmer), 300)

    def test_farmer_sees_available_credit(self):
        InvestmentCredit.objects.create(user=self.farmer, principal_amount=1, duration_months=1,
                                        monthly_profit_percent=1, status='approved', credit_amount=500)
        self.login(self.farmer)
        self.assertEqual(self.client.get('/finance/summary/').data['available_credit'], 500)

    def test_farmer_cannot_use_admin_endpoints(self):
        self.login(self.farmer)
        self.assertEqual(self.client.get('/finance/admin/plans/investment/').status_code, 403)


@override_settings(SMS_IR_PLAN_REGISTERED_TEMPLATE_ID=11, SMS_IR_PLAN_APPROVED_TEMPLATE_ID=12,
                   SMS_IR_PLAN_REJECTED_TEMPLATE_ID=13)
class PlanSMSTests(TestCase):
    """SMS.ir is never called for real: send_template is replaced."""

    def setUp(self):
        self.farmer = User.objects.create(username='09120000001', is_verified=True, first_name='Ali', last_name='Ahmadi')
        self.admin = User.objects.create(username='09120000002', is_admin=True)
        self.client = APIClient()
        self.plan = InvestmentCredit.objects.create(user=self.farmer, principal_amount=1, duration_months=1,
                                                    monthly_profit_percent=1)
        self.url = f'/finance/admin/plans/investment/{self.plan.id}/'

    def sent(self, user, method, url, body):
        """Run one request; return the SMS sent after the commit."""
        self.client.force_authenticate(user)
        with patch('finance.notifications.send_template') as send, self.captureOnCommitCallbacks(execute=True), \
                patch('finance.notifications._in_background', side_effect=lambda send_sms: send_sms()):  # no thread
            getattr(self.client, method)(url, body, format='json')
        return [c.args for c in send.call_args_list]

    def test_registered(self):
        body = {'principal_amount': 1000, 'duration_months': 12, 'monthly_profit_percent': 2}
        self.assertEqual(self.sent(self.farmer, 'post', '/finance/plans/investment/', body),
                         [('09120000001', 11, {'NAME': 'Ali Ahmadi', 'PLAN': 'سرمایه‌گذاری'})])

    def test_approved_once(self):
        body = {'status': 'approved', 'credit_amount': 5000000}
        self.assertEqual(self.sent(self.admin, 'patch', self.url, body),
                         [('09120000001', 12, {'NAME': 'Ali Ahmadi', 'PLAN': 'سرمایه‌گذاری', 'CREDIT': '5,000,000'})])
        self.assertEqual(self.sent(self.admin, 'patch', self.url, body), [])  # no real change, no second SMS

    def test_rejected_with_missing_documents(self):
        body = {'status': 'rejected', 'missing_documents': ['کارت ملی', 'چک']}
        self.assertEqual(self.sent(self.admin, 'patch', self.url, body),
                         [('09120000001', 13, {'NAME': 'Ali Ahmadi', 'PLAN': 'سرمایه‌گذاری', 'DOC': 'کارت ملی، چک'})])

    def test_failed_request_sends_nothing(self):
        self.assertEqual(self.sent(self.admin, 'patch', self.url, {'status': 'approved'}), [])  # no credit_amount

    @override_settings(SMS_IR_PLAN_REJECTED_TEMPLATE_ID=0)
    def test_no_template_no_sms(self):
        self.assertEqual(self.sent(self.admin, 'patch', self.url, {'status': 'rejected'}), [])


    def test_plan_submission_limited_per_day(self):
        self.client.force_authenticate(self.farmer)
        body = {'principal_amount': 1000, 'duration_months': 12, 'monthly_profit_percent': 2}
        with patch('finance.notifications.send_template'):
            codes = [self.client.post('/finance/plans/investment/', body, format='json').status_code for _ in range(21)]
        self.assertEqual((codes[:20], codes[20]), ([201] * 20, 429))  # each plan sends a paid SMS
