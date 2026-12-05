import calendar
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce
from django.utils.translation import gettext_lazy as _


def _add_months(start, months):
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return start.replace(year=year, month=month, day=day)


class CreditStatus(models.TextChoices):
    PENDING = 'pending', _('Initial registration')
    INSPECTED = 'inspected', _('Inspected by agronomist')
    APPROVED = 'approved', _('Approved')
    REJECTED = 'rejected', _('Rejected')


class InvestmentCredit(models.Model):
    """Money the user deposits for a chosen term, with a monthly profit."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='investment_credits', verbose_name=_('user'),)
    status = models.CharField( _('status'), max_length=16, choices=CreditStatus.choices, default=CreditStatus.PENDING)
    credit_amount = models.DecimalField(_('credit amount'), max_digits=14,decimal_places=0, null=True, blank=True)
    principal_amount = models.DecimalField(_('principal amount'), max_digits=14, decimal_places=0)
    duration_months = models.PositiveSmallIntegerField(_('duration (months)'))
    investment_start_date = models.DateField(_('investment start date'), null=True, blank=True)
    monthly_profit_percent = models.DecimalField(_('monthly profit percent'), max_digits=5, decimal_places=2)
    birth_certificate_image = models.FileField(_('birth certificate image'), upload_to='finance/investment_credits/birth_certificates/%Y/%m/', blank=True)
    national_id_card_image = models.FileField(_('national ID card image'), upload_to='finance/investment_credits/national_id_cards/%Y/%m/', blank=True)

    class Meta:
        verbose_name = _('investment-backed credit')
        verbose_name_plural = _('investment-backed credits')

    def __str__(self):
        return f'{self.user} / {self.principal_amount}'


class CooperativeCultivationCredit(models.Model):
    """A percentage of the harvest"""

    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='cooperative_cultivation_credits',verbose_name=_('user'))
    status = models.CharField(_('status'),max_length=16,choices=CreditStatus.choices,default=CreditStatus.PENDING)
    credit_amount = models.DecimalField(_('credit amount'),max_digits=14,decimal_places=0,null=True,blank=True)
    agronomist = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='cooperative_cultivation_assessments',verbose_name=_('agronomist'),null=True,blank=True)
    crop_name = models.CharField(_('crop'), max_length=150)
    land_address = models.CharField(_('land address'), max_length=255)
    land_area = models.DecimalField(_('land area (hectares)'), max_digits=10, decimal_places=2)
    harvest_share_percent = models.DecimalField(_('harvest share percent'),max_digits=5,decimal_places=2,null=True,blank=True,)

    class Meta:
        verbose_name = _('cooperative cultivation-backed credit')
        verbose_name_plural = _('cooperative cultivation-backed credits')

    def __str__(self):
        return f'{self.crop_name} ({self.user})'


class ProductCredit(models.Model):

    class Unit(models.TextChoices):
        KILOGRAM = 'kg', _('Kilogram')
        TON = 'ton', _('Ton')

    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='product_credits',verbose_name=_('user'))
    status = models.CharField(_('status'),max_length=16,choices=CreditStatus.choices,default=CreditStatus.PENDING)
    credit_amount = models.DecimalField(_('credit amount'),max_digits=14,decimal_places=0,null=True,blank=True)
    agronomist = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='product_credit_assessments',verbose_name=_('agronomist'),null=True,blank=True)
    crop_name = models.CharField(_('crop'), max_length=150)
    land_address = models.CharField(_('land address'), max_length=255)
    land_area = models.DecimalField(_('land area (hectares)'), max_digits=10, decimal_places=2)
    quantity = models.DecimalField(_('quantity'),max_digits=12,decimal_places=3,null=True,blank=True)
    unit = models.CharField(_('unit'),max_length=8,choices=Unit.choices,blank=True)

    class Meta:
        verbose_name = _('product-backed credit')
        verbose_name_plural = _('product-backed credits')

    def __str__(self):
        return f'{self.crop_name} ({self.user})'


class BankRankCredit(models.Model):

    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='bank_rank_credits',verbose_name=_('user'))
    status = models.CharField(_('status'),max_length=16,choices=CreditStatus.choices,default=CreditStatus.PENDING)
    credit_amount = models.DecimalField(_('credit amount'),max_digits=14,decimal_places=0,null=True,blank=True)
    bank_rank = models.CharField(_('bank rank'), max_length=32)
    birth_certificate_image = models.FileField(_('birth certificate image'), upload_to='finance/bank_rank_credits/birth_certificates/%Y/%m/', blank=True)
    national_id_card_image = models.FileField(_('national ID card image'), upload_to='finance/bank_rank_credits/national_id_cards/%Y/%m/', blank=True)
    # Finnotech credit report (score, risk), from /verification/credit-report/<plan id>/
    credit_assessment_id = models.CharField(_('credit assessment ID'), max_length=64, blank=True)
    credit_report = models.JSONField(_('credit report'), null=True, blank=True)
    credit_report_pdf = models.FileField(_('credit report PDF'), upload_to='finance/bank_rank_credits/credit_reports/%Y/%m/', blank=True)

    class Meta:
        verbose_name = _('bank rank credit')
        verbose_name_plural = _('bank rank credits')

    def __str__(self):
        return f'{self.bank_rank} ({self.user})'


class Document(models.Model):
    """Collateral document attached to a bank-rank credit."""

    class DocumentType(models.TextChoices):
        PROPERTY_DEED = 'property_deed', _('Property deed')
        PROMISSORY_NOTE = 'promissory_note', _('Promissory note')
        CHEQUE = 'cheque', _('Cheque')
        OTHER = 'other', _('Other')

    bank_rank_credit = models.ForeignKey(BankRankCredit,on_delete=models.CASCADE,related_name='documents',verbose_name=_('bank rank credit'))
    document_type = models.CharField(_('document type'),max_length=32,choices=DocumentType.choices)
    document_number = models.CharField(_('document number'), max_length=64, blank=True)
    file = models.FileField(_('file'),upload_to='finance/documents/%Y/%m/',blank=True)

    class Meta:
        verbose_name = _('document')
        verbose_name_plural = _('documents')

    def __str__(self):
        return self.get_document_type_display()


def _sum_for_user(queryset, field):
    """Subquery: sum of `field` in `queryset` for the outer user (0 if nothing)."""
    total = queryset.filter(user=OuterRef('pk')).values('user').annotate(total=Sum(field)).values('total')
    return Coalesce(Subquery(total), Decimal('0'), output_field=models.DecimalField(max_digits=16, decimal_places=0))


def _approved(model):
    return _sum_for_user(model.objects.filter(status=CreditStatus.APPROVED), 'credit_amount')


def available_credit(user, exclude_payment=None):
    """Approved credit left for a user after existing payments, in one query."""
    payments = Payment.objects.all()
    if getattr(exclude_payment, 'pk', None):
        payments = payments.exclude(pk=exclude_payment.pk)
    granted = (_approved(InvestmentCredit) + _approved(CooperativeCultivationCredit)
               + _approved(ProductCredit) + _approved(BankRankCredit))
    spent = _sum_for_user(payments, 'total_credit_amount')
    return get_user_model().objects.filter(pk=user.pk).annotate(left=granted - spent).values_list('left', flat=True).get()


class PaymentStatus(models.TextChoices):
    PENDING = 'pending', _('Pending')
    ACTIVE = 'active', _('Active')
    COMPLETED = 'completed', _('Completed')


class InstallmentStatus(models.TextChoices):
    UNPAID = 'unpaid', _('Unpaid')
    PAID = 'paid', _('Paid')
    OVERDUE = 'overdue', _('Overdue')


class Payment(models.Model):
    """Credit consumed by the user and repaid in installments."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='payments', verbose_name=_('user'))
    total_credit_amount = models.DecimalField(_('total credit amount'), max_digits=14, decimal_places=0)
    start_date = models.DateField(_('start date'))
    installment_count = models.PositiveSmallIntegerField(_('installment count'), validators=[MinValueValidator(1)])
    status = models.CharField(_('status'), max_length=16, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)

    class Meta:
        verbose_name = _('payment')
        verbose_name_plural = _('payments')

    def __str__(self):
        return f'{self.user} / {self.total_credit_amount}'

    def clean(self):
        super().clean()
        if self.user_id is None or self.total_credit_amount is None:
            return
        available = available_credit(self.user, exclude_payment=self)
        if self.total_credit_amount > available:
            raise ValidationError({
                'total_credit_amount': _(
                    'Payment amount exceeds available credit (%(available)s).'
                ) % {'available': available},
            })

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.user_id is not None:
                get_user_model().objects.select_for_update().get(pk=self.user_id)
            self.full_clean()
            is_new = self.pk is None
            super().save(*args, **kwargs)
            if is_new:
                self.create_installments()

    def create_installments(self):
        count = self.installment_count
        base_amount = self.total_credit_amount // count
        remainder = self.total_credit_amount - base_amount * count
        Installment.objects.bulk_create([
            Installment(
                payment=self,
                amount=base_amount + (remainder if index == count - 1 else 0),
                due_date=_add_months(self.start_date, index),
                status=InstallmentStatus.UNPAID,
            )
            for index in range(count)
        ])


class Installment(models.Model):
    """One repayment of a payment plan."""

    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='installments', verbose_name=_('payment'))
    amount = models.DecimalField(_('amount'), max_digits=14, decimal_places=0)
    due_date = models.DateField(_('due date'))
    status = models.CharField(_('payment status'), max_length=16, choices=InstallmentStatus.choices, default=InstallmentStatus.UNPAID)

    class Meta:
        verbose_name = _('installment')
        verbose_name_plural = _('installments')
        ordering = ['due_date']

    def __str__(self):
        return f'{self.payment_id} / {self.due_date}'
