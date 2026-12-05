from typing import cast

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from auth_user.permissions import IsVerified
from finance.models import Payment

from .models import CartItem, Product, Transaction
from .serializers import (
    CartItemSerializer,
    CartQuantitySerializer,
    CheckoutSerializer,
    ProductSerializer,
    TransactionSerializer,
)


class ProductPage(PageNumberPagination):
    """Products come 20 per page: ?page=2 for the next ones."""
    page_size = 20


@extend_schema(summary='List active products.')
class ProductListView(ListAPIView):
    permission_classes = (AllowAny,)
    pagination_class = ProductPage
    serializer_class = ProductSerializer
    queryset = Product.objects.filter(is_active=True).order_by("pk")


@extend_schema(summary='Return one active product.')
class ProductDetailView(RetrieveAPIView):
    permission_classes = (AllowAny,)
    serializer_class = ProductSerializer
    queryset = Product.objects.filter(is_active=True)


@extend_schema(summary='List the signed-in user cart.')
class CartView(ListAPIView):
    permission_classes = (IsAuthenticated,)
    serializer_class = CartItemSerializer

    def get_queryset(self):
        return (
            CartItem.objects.filter(user_id=self.request.user.pk)
            .select_related("product")
            .order_by("pk")
        )


class CartItemView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        summary='Set a product quantity in the cart.',
        request=CartQuantitySerializer,
        responses={200: CartItemSerializer, 201: CartItemSerializer},
    )
    @transaction.atomic
    def put(self, request, product_id):
        serializer = CartQuantitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart_data = cast("dict[str, int]", serializer.validated_data)
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        product = get_object_or_404(Product, pk=product_id, is_active=True)
        item, created = CartItem.objects.update_or_create(
            user=request.user,
            product=product,
            defaults=cart_data,
        )
        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(
            CartItemSerializer(item, context={"request": request}).data,
            status=response_status,
        )

    @extend_schema(summary='Remove a product from the cart.', request=None, responses={204: None})
    @transaction.atomic
    def delete(self, request, product_id):
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        CartItem.objects.filter(user_id=request.user.pk, product_id=product_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CheckoutView(APIView):
    permission_classes = (IsVerified,)

    @extend_schema(
        summary='Buy the cart on credit and create installments.',
        request=CheckoutSerializer,
        responses={201: TransactionSerializer},
    )
    @transaction.atomic
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        checkout_data = cast("dict[str, int]", serializer.validated_data)
        installment_count = checkout_data["installment_count"]

        # Serialize cart edits and checkouts using the same user lock as Payment.save().
        user = get_user_model().objects.select_for_update().get(pk=request.user.pk)
        cart_items = CartItem.objects.filter(user_id=user.pk)
        cart = list(cart_items.select_related("product").order_by("pk"))
        if not cart:
            raise ValidationError({"cart": "Your cart is empty."})
        if any(not item.product.is_active for item in cart):
            raise ValidationError(
                {"cart": "Remove unavailable products before checking out."}
            )

        total = sum(item.product.price * item.quantity for item in cart)
        if installment_count > total:
            raise ValidationError(
                {"installment_count": "Each installment must be at least one unit."}
            )

        try:
            payment = Payment.objects.create(
                user=user,
                total_credit_amount=total,
                start_date=timezone.localdate(),
                installment_count=installment_count,
            )
        except DjangoValidationError as error:
            raise ValidationError(error.message_dict) from error

        purchase = Transaction.objects.create(
            payment=payment,
            items=[
                {
                    "product_id": item.product.pk,
                    "name": item.product.name,
                    "unit_price": str(item.product.price),
                    "quantity": item.quantity,
                }
                for item in cart
            ],
        )
        cart_items.delete()
        return Response(
            TransactionSerializer(purchase).data, status=status.HTTP_201_CREATED
        )
