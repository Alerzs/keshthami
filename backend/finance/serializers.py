from decimal import Decimal

from django.core.validators import FileExtensionValidator
from django.utils import timezone
from rest_framework import serializers

from .models import Document, Installment, InstallmentStatus, Payment


def max_5mb(file):
    if file.size > 5 * 1024 * 1024:
        raise serializers.ValidationError('File must be 5 MB or smaller.')


# validation for user input (checked before saving; read-only fields are skipped)
FILE_RULES = {'validators': [FileExtensionValidator(['jpg', 'jpeg', 'png', 'pdf']), max_5mb]}
PERCENT = {'min_value': 0, 'max_value': 100}
FIELD_RULES = {
    'principal_amount': {'min_value': 1},
    'credit_amount': {'min_value': 1},
    'duration_months': {'min_value': 1},
    'monthly_profit_percent': PERCENT,
    'harvest_share_percent': PERCENT,
    'land_area': {'min_value': Decimal('0.01')},
    'quantity': {'min_value': Decimal('0.001')},
    'birth_certificate_image': FILE_RULES,
    'national_id_card_image': FILE_RULES,
}


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ['id', 'document_type', 'document_number', 'file']
        extra_kwargs = {'file': FILE_RULES}


def plan_serializer(model, user_fields, admin_fields, admin=False, extra=None):
    """Serializer for one plan type. Users can't edit status, credit or admin fields."""
    extra = dict(extra or {})  # copy: don't change the shared BANK_EXTRA
    if admin:  # names of missing documents, sent in the rejection SMS (not stored)
        extra['missing_documents'] = serializers.ListField(
            child=serializers.CharField(max_length=100), write_only=True, required=False)
    fields = ['id', 'user', 'status', 'credit_amount', *user_fields, *admin_fields, *extra]
    meta = type('Meta', (), {
        'model': model,
        'fields': fields,
        'read_only_fields': ['user'] if admin else ['user', 'status', 'credit_amount', *admin_fields],
        'extra_kwargs': {name: rules for name, rules in FIELD_RULES.items() if name in fields},
    })
    attrs = {'Meta': meta, **extra}
    return type(f'{model.__name__}{"Admin" if admin else ""}Serializer', (serializers.ModelSerializer,), attrs)


class InstallmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Installment
        fields = ['id', 'payment', 'amount', 'due_date', 'status']
        read_only_fields = ['payment', 'amount', 'due_date']

    def validate_status(self, value):
        if value == InstallmentStatus.OVERDUE:
            raise serializers.ValidationError('Overdue is computed automatically. Send paid or unpaid.')
        return value

    def to_representation(self, obj):
        data = super().to_representation(obj)
        if obj.status == InstallmentStatus.UNPAID and obj.due_date < timezone.localdate():
            data['status'] = InstallmentStatus.OVERDUE  # computed on read, not stored
        return data


class PaymentSerializer(serializers.ModelSerializer):
    installments = InstallmentSerializer(many=True, read_only=True)
    items = serializers.JSONField(source='shop_transaction.items', read_only=True, default=list)  # sabad kharid
    paid = serializers.SerializerMethodField()
    remaining = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = ['id', 'user', 'total_credit_amount', 'paid', 'remaining', 'start_date',
                  'installment_count', 'status', 'items', 'installments']

    def get_paid(self, obj) -> Decimal:
        return sum(i.amount for i in obj.installments.all() if i.status == InstallmentStatus.PAID)

    def get_remaining(self, obj) -> Decimal:
        return obj.total_credit_amount - self.get_paid(obj)
