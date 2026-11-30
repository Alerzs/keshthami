from django.contrib import admin

from .models import CartItem, Product, Transaction


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'category')


class ReadOnlyShopAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CartItem)
class CartItemAdmin(ReadOnlyShopAdmin):
    list_display = ('user', 'product', 'quantity')
    list_select_related = ('user', 'product')
    search_fields = ('user__username', 'product__name')


@admin.register(Transaction)
class TransactionAdmin(ReadOnlyShopAdmin):
    list_display = ('id', 'payment__user', 'payment__total_credit_amount', 'created_at')
    list_select_related = ('payment__user',)
    search_fields = ('=id', 'payment__user__username')
    ordering = ('-created_at',)
