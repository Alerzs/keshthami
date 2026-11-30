from datetime import date, timedelta

from django.test import TestCase
from rest_framework.test import APIClient

from auth_user.models import User

from .models import BankRankCredit, CooperativeCultivationCredit, InvestmentCredit, Payment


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
        return self.client.post('/api/finance/plans/investment/', body, format='json')

    def test_farmer_creates_plan_but_cannot_set_admin_fields(self):
        r = self.create_investment()
        self.assertEqual(r.status_code, 201)
        plan = InvestmentCredit.objects.get()
        self.assertEqual((plan.user, plan.status, plan.credit_amount), (self.farmer, 'pending', None))

    def test_unverified_user_is_blocked(self):
        self.farmer.is_verified = False
        self.farmer.save()
        self.assertEqual(self.create_investment().status_code, 403)

    def test_unknown_plan_type(self):
        self.login(self.farmer)
        self.assertEqual(self.client.post('/api/finance/plans/car/', {}, format='json').status_code, 404)

    def test_my_plans_shows_only_mine(self):
        self.create_investment()
        other = User.objects.create(username='09120000003', is_verified=True)
        InvestmentCredit.objects.create(user=other, principal_amount=1, duration_months=1, monthly_profit_percent=1)
        self.login(self.farmer)
        self.assertEqual(len(self.client.get('/api/finance/plans/').data['investment']), 1)

    def test_bank_document_only_on_own_plan(self):
        plan = BankRankCredit.objects.create(user=self.farmer, bank_rank='A')
        self.login(self.farmer)
        url = f'/api/finance/plans/bank/{plan.id}/documents/'
        self.assertEqual(self.client.post(url, {'document_type': 'cheque', 'document_number': '123'}).status_code, 201)
        self.assertEqual(self.client.get('/api/finance/plans/').data['bank'][0]['documents'][0]['document_number'], '123')
        self.login(User.objects.create(username='09120000004', is_verified=True))
        self.assertEqual(self.client.post(url, {'document_type': 'cheque'}).status_code, 404)

    def test_admin_approval_creates_payment_and_installments(self):
        self.create_investment()
        plan = InvestmentCredit.objects.get()
        self.login(self.admin)
        url = f'/api/finance/admin/plans/investment/{plan.id}/'
        # approval without payment info is rejected
        self.assertEqual(self.client.patch(url, {'status': 'approved', 'credit_amount': 1200}, format='json').status_code, 400)
        r = self.client.patch(url, {'status': 'approved', 'credit_amount': 1200,
                                    'start_date': '2026-12-01', 'installment_count': 3}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        payment = Payment.objects.get()
        self.assertEqual((payment.total_credit_amount, payment.installments.count()), (1200, 3))
        self.assertEqual(payment.installments.first().due_date, date(2026, 12, 1))
        # editing credit later is allowed and doesn't create another payment
        self.assertEqual(self.client.patch(url, {'credit_amount': 1500}, format='json').status_code, 200)
        self.assertEqual(Payment.objects.count(), 1)

    def test_cooperative_needs_inspection_before_approval(self):
        plan = CooperativeCultivationCredit.objects.create(user=self.farmer, crop_name='wheat', land_address='x', land_area=2)
        self.login(self.admin)
        url = f'/api/finance/admin/plans/cooperative/{plan.id}/'
        approve = {'status': 'approved', 'credit_amount': 100, 'start_date': '2026-12-01', 'installment_count': 2}
        self.assertEqual(self.client.patch(url, approve, format='json').status_code, 400)  # no inspection yet
        r = self.client.patch(url, {'status': 'inspected', 'harvest_share_percent': 30}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(self.client.patch(url, approve, format='json').status_code, 200)
        self.assertEqual(Payment.objects.count(), 1)

    def test_rejected_and_wrong_statuses_are_blocked(self):
        plan = CooperativeCultivationCredit.objects.create(user=self.farmer, crop_name='wheat', land_address='x', land_area=2)
        self.login(self.admin)
        url = f'/api/finance/admin/plans/cooperative/{plan.id}/'
        self.assertEqual(self.client.patch(url, {'status': 'rejected'}, format='json').status_code, 200)
        self.assertEqual(self.client.patch(url, {'status': 'inspected'}, format='json').status_code, 400)  # rejected is final
        self.create_investment()
        self.login(self.admin)
        url = f'/api/finance/admin/plans/investment/{InvestmentCredit.objects.get().id}/'
        self.assertEqual(self.client.patch(url, {'status': 'inspected'}, format='json').status_code, 400)  # investment has 2 steps

    def test_admin_lists_and_updates_installments(self):
        self.test_admin_approval_creates_payment_and_installments()
        r = self.client.get(f'/api/finance/admin/installments/?user={self.farmer.id}')
        self.assertEqual(len(r.data), 3)
        r = self.client.patch(f'/api/finance/admin/installments/{r.data[0]["id"]}/', {'status': 'paid'}, format='json')
        self.assertEqual(r.data['status'], 'paid')
        self.assertEqual(len(self.client.get('/api/finance/admin/payments/').data), 1)

    def test_farmer_sees_only_own_installments(self):
        self.test_admin_approval_creates_payment_and_installments()
        other = User.objects.create(username='09120000003', is_verified=True)
        self.login(other)
        self.assertEqual(self.client.get('/api/finance/payments/').data, [])
        self.login(self.farmer)
        r = self.client.get('/api/finance/payments/')
        self.assertEqual(len(r.data), 1)
        self.assertEqual(len(r.data[0]['installments']), 3)

    def test_payment_completes_when_all_installments_paid(self):
        self.test_admin_approval_creates_payment_and_installments()
        ids = list(Payment.objects.get().installments.values_list('id', flat=True))
        for i in ids:
            self.client.patch(f'/api/finance/admin/installments/{i}/', {'status': 'paid'}, format='json')
            expected = 'completed' if i == ids[-1] else 'active'
            self.assertEqual(Payment.objects.get().status, expected)

    def test_past_unpaid_installment_shows_overdue(self):
        self.test_admin_approval_creates_payment_and_installments()
        Payment.objects.get().installments.update(due_date=date.today() - timedelta(days=1))
        r = self.client.get('/api/finance/admin/installments/')
        self.assertEqual({i['status'] for i in r.data}, {'overdue'})

    def test_farmer_sees_available_credit(self):
        InvestmentCredit.objects.create(user=self.farmer, principal_amount=1, duration_months=1,
                                        monthly_profit_percent=1, status='approved', credit_amount=500)
        self.login(self.farmer)
        self.assertEqual(self.client.get('/api/finance/credit/').data['available_credit'], 500)

    def test_farmer_cannot_use_admin_endpoints(self):
        self.login(self.farmer)
        self.assertEqual(self.client.get('/api/finance/admin/plans/').status_code, 403)
