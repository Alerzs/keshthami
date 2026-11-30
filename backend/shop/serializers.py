from rest_framework import serializers

from .models import CartItem, Product, Transaction


class ProductSerializer(serializers.ModelSerializer):
    category_label = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model = Product
        fields = ('id', 'name', 'description', 'category', 'category_label', 'image', 'price', 'is_active')


class CartItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)

    class Meta:
        model = CartItem
        fields = ('product', 'quantity')


class CartQuantitySerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1, max_value=2_147_483_647)


class CheckoutSerializer(serializers.Serializer):
    installment_count = serializers.IntegerField(min_value=1, max_value=32_767, default=1)


class TransactionSerializer(serializers.ModelSerializer):
    total = serializers.DecimalField(
        source='payment.total_credit_amount', max_digits=14, decimal_places=0, read_only=True,
    )
    installment_count = serializers.IntegerField(source='payment.installment_count', read_only=True)

    class Meta:
        model = Transaction
        fields = ('id', 'payment', 'items', 'total', 'installment_count', 'created_at')
