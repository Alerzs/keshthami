from django.utils import timezone
from rest_framework import serializers

from .models import Document, Installment, Payment


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ['id', 'document_type', 'document_number', 'file']


def plan_serializer(model, user_fields, admin_fields, admin=False, extra=None):
    """Serializer for one plan type. Users can't edit status, credit or admin fields."""
    extra = dict(extra or {})
    if admin:  # needed the first time a plan is approved, to create the payment
        extra['start_date'] = serializers.DateField(write_only=True, required=False)
        extra['installment_count'] = serializers.IntegerField(write_only=True, required=False, min_value=1)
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

    class Meta:
        model = Payment
        fields = ['id', 'user', 'total_credit_amount', 'start_date', 'installment_count', 'status', 'installments']
