from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import Document, Installment, Payment


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ['id', 'document_type', 'document_number', 'file']


def plan_serializer(model, user_fields, admin_fields, admin=False, extra=None):
    """Serializer for one plan type. Users can't edit status, credit or admin fields."""
    extra = extra or {}
    meta = type('Meta', (), {
        'model': model,
        'fields': ['id', 'user', 'status', 'credit_amount', *user_fields, *admin_fields, *extra],
        'read_only_fields': ['user'] if admin else ['user', 'status', 'credit_amount', *admin_fields],
    })
    attrs = {'Meta': meta, **extra}
    return type(f'{model.__name__}{"Admin" if admin else ""}Serializer', (serializers.ModelSerializer,), attrs)


class InstallmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Installment
        fields = ['id', 'payment', 'amount', 'due_date', 'status']
        read_only_fields = ['payment', 'amount', 'due_date']

    def to_representation(self, obj):
        data = super().to_representation(obj)
        if obj.status == 'unpaid' and obj.due_date < timezone.localdate():
            data['status'] = 'overdue'  # computed on read, not stored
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
        return sum(i.amount for i in obj.installments.all() if i.status == 'paid')

    def get_remaining(self, obj) -> Decimal:
        return obj.total_credit_amount - self.get_paid(obj)
