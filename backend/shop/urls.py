from django.urls import path

from .views import (
    CartItemView,
    CartView,
    CheckoutView,
    ProductDetailView,
    ProductListView,
)

app_name = 'shop'

urlpatterns = [
    path('products/', ProductListView.as_view(), name='product-list'),
    path('products/<int:pk>/', ProductDetailView.as_view(), name='product-detail'),
    path('cart/', CartView.as_view(), name='cart'),
    path('cart/items/<int:product_id>/', CartItemView.as_view(), name='cart-item'),
    path('checkout/', CheckoutView.as_view(), name='checkout'),
]
