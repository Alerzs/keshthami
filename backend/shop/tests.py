from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from finance.models import (
    BankRankCredit,
    CreditStatus,
    Installment,
    Payment,
    available_credit,
)

from .models import CartItem, Product, Transaction


class ShopAPITests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='09123456789', is_verified=True)
        self.product = Product.objects.create(name='Seeds', price=101)
        self.item_url = reverse('shop:cart-item', args=[self.product.pk])
        self.cart_url = reverse('shop:cart')
        self.checkout_url = reverse('shop:checkout')

    def test_public_catalog_only_shows_active_products(self):
        inactive = Product.objects.create(name='Unavailable', price=100, is_active=False)

        response = self.client.get(reverse('shop:product-list'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item['id'] for item in response.data['results']], [self.product.pk])
        self.assertEqual(self.client.get(reverse('shop:product-detail', args=[self.product.pk])).data['price'], '101')
        self.assertEqual(
            self.client.get(reverse('shop:product-detail', args=[inactive.pk])).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(self.client.get(self.cart_url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_catalog_comes_20_per_page(self):
        Product.objects.bulk_create(Product(name=f'P{i}', price=10) for i in range(20))  # 21 with setUp's

        first = self.client.get(reverse('shop:product-list'))

        self.assertEqual((first.data['count'], len(first.data['results'])), (21, 20))
        self.assertEqual(len(self.client.get(first.data['next']).data['results']), 1)

    def test_cart_sets_quantity_and_is_private(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.put(self.item_url, {'quantity': 0}).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.put(self.item_url, {'quantity': 1}).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.client.put(self.item_url, {'quantity': 2}).status_code, status.HTTP_200_OK)
        self.assertEqual([item['quantity'] for item in self.client.get(self.cart_url).data], [2])

        other_user = get_user_model().objects.create_user(username='09123456780')
        self.client.force_authenticate(other_user)
        self.assertEqual(self.client.get(self.cart_url).data, [])
        self.assertEqual(self.client.delete(self.item_url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(self.user.cart_items.exists())
        self.assertEqual(self.client.post(self.checkout_url, {}).status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.delete(self.item_url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(self.user.cart_items.exists())

    def test_checkout_records_prices_and_creates_installments_once(self):
        BankRankCredit.objects.create(user=self.user, bank_rank='A', status=CreditStatus.APPROVED, credit_amount=500)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(self.user)}')
        self.client.put(self.item_url, {'quantity': 2})

        response = self.client.post(self.checkout_url, {'installment_count': 3})

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data['total'], '202')
        payment = Payment.objects.get(pk=response.data['payment'], user=self.user)
        self.assertEqual(list(payment.installments.values_list('amount', flat=True)), [67, 67, 68])
        self.assertEqual(available_credit(self.user), 298)
        self.assertFalse(self.user.cart_items.exists())
        self.assertEqual(self.client.post(self.checkout_url, {}).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Payment.objects.count(), 1)

        product_id = self.product.pk
        self.product.delete()
        purchase = Transaction.objects.get(payment=payment)
        self.assertEqual(purchase.items, [{
            'product_id': product_id,
            'name': 'Seeds',
            'unit_price': '101',
            'quantity': 2,
        }])

    def test_checkout_failure_keeps_cart_and_creates_no_payment(self):
        BankRankCredit.objects.create(user=self.user, bank_rank='A', credit_amount=500)
        self.client.force_authenticate(self.user)
        self.client.put(self.item_url, {'quantity': 1})

        response = self.client.post(self.checkout_url, {})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('total_credit_amount', response.data)
        self.assertTrue(self.user.cart_items.exists())
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(Installment.objects.exists())
        self.assertFalse(Transaction.objects.exists())

    def test_checkout_rolls_back_payment_when_purchase_record_fails(self):
        BankRankCredit.objects.create(user=self.user, bank_rank='A', status=CreditStatus.APPROVED, credit_amount=500)
        self.client.force_authenticate(self.user)
        self.client.put(self.item_url, {'quantity': 1})

        with (
            patch('shop.views.Transaction.objects.create', side_effect=RuntimeError('Purchase could not be saved')),
            self.assertRaisesMessage(RuntimeError, 'Purchase could not be saved'),
        ):
            self.client.post(self.checkout_url, {})

        self.assertTrue(self.user.cart_items.exists())
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(Installment.objects.exists())

    def test_checkout_rejects_products_deactivated_after_adding_to_cart(self):
        self.client.force_authenticate(self.user)
        self.client.put(self.item_url, {'quantity': 1})
        self.product.is_active = False
        self.product.save(update_fields=['is_active'])

        response = self.client.post(self.checkout_url, {})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('cart', response.data)
        self.assertTrue(self.user.cart_items.exists())
        self.assertFalse(Payment.objects.exists())


class ShopAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(username='09123456789', password='admin-test-password')
        cls.product = Product.objects.create(name='Seeds', price=101)

    def setUp(self):
        self.client.force_login(self.admin)

    def test_admin_uploads_product_image_and_category_for_catalog(self):
        image = BytesIO()
        Image.new('RGB', (2, 2)).save(image, format='PNG')
        upload = SimpleUploadedFile('seeds.png', image.getvalue(), content_type='image/png')
        product_url = reverse('admin:shop_product_change', args=[self.product.pk])
        self.assertContains(self.client.get(product_url), '<option value="fertilizer">کود</option>', html=True)

        with TemporaryDirectory() as media_root, self.settings(MEDIA_ROOT=media_root):
            response = self.client.post(product_url, {
                'name': self.product.name,
                'category': Product.Category.FERTILIZER,
                'image': upload,
                'price': self.product.price,
                'is_active': 'on',
            })

            self.assertEqual(response.status_code, 302)
            self.product.refresh_from_db()
            self.assertTrue(Path(media_root, self.product.image.name).is_file())
            payload = self.client.get(reverse('shop:product-detail', args=[self.product.pk])).json()
            self.assertEqual(payload['category'], 'fertilizer')
            self.assertEqual(payload['category_label'], 'کود')
            self.assertEqual(payload['image'], 'http://testserver/media/shop/products/seeds.png')

    def test_admin_can_view_carts_and_transactions(self):
        cart_item = CartItem.objects.create(user=self.admin, product=self.product)
        BankRankCredit.objects.create(
            user=self.admin, bank_rank='A', status=CreditStatus.APPROVED, credit_amount=200,
        )
        payment = Payment.objects.create(
            user=self.admin, total_credit_amount=101, start_date=timezone.localdate(), installment_count=1,
        )
        purchase = Transaction.objects.create(payment=payment, items=[])

        dashboard = self.client.get(reverse('admin:index'))
        for model_name, record in (('cartitem', cart_item), ('transaction', purchase)):
            with self.subTest(model=model_name):
                self.assertContains(dashboard, reverse(f'admin:shop_{model_name}_changelist'))
                detail = reverse(f'admin:shop_{model_name}_change', args=[record.pk])
                self.assertEqual(self.client.get(detail).status_code, 200)
                self.assertEqual(self.client.post(detail, {}).status_code, 403)
