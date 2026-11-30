from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Product(models.Model):
    class Category(models.TextChoices):
        PIPE = 'pipe', 'لوله'
        DRIP_TAPE = 'drip_tape', 'نوار تیپ'
        FERTILIZER = 'fertilizer', 'کود'
        PESTICIDE = 'pesticide', 'سم'
        POLYETHYLENE_PIPE = 'polyethylene_pipe', 'لوله پلی اتیلن'

    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=100, choices=Category.choices, blank=True)
    image = models.ImageField(upload_to='shop/products/', blank=True)
    price = models.DecimalField(
        max_digits=14, decimal_places=0, validators=[MinValueValidator(1)],
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = (
            models.CheckConstraint(condition=models.Q(price__gt=0), name='shop_product_positive_price'),
        )

    def __str__(self):
        return self.name


class CartItem(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cart_items',
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = (
            models.UniqueConstraint(fields=['user', 'product'], name='shop_cart_item_unique_product'),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name='shop_cart_item_positive_quantity'),
        )


class Transaction(models.Model):
    payment = models.OneToOneField(
        'finance.Payment', on_delete=models.PROTECT, related_name='shop_transaction',
    )
    # Keep the purchased names and prices even if the catalog changes.
    items = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
