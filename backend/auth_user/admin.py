from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .forms import UserChangeForm, UserCreationForm
from .models import OTP, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    list_display = (
        'username',
        'first_name',
        'last_name',
        'national_code',
        'is_verified',
        'is_admin',
        'is_staff',
    )
    search_fields = ('username', 'first_name', 'last_name', 'national_code')
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'national_code', 'email')}),
        (
            'Permissions',
            {'fields': (
                'is_active',
                'is_verified',
                'is_admin',
                'is_staff',
                'is_superuser',
                'groups',
                'user_permissions',
            )},
        ),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )


@admin.register(OTP)
class OTPAdmin(admin.ModelAdmin):
    list_display = ('phone_number', 'purpose', 'attempts', 'created_at', 'expires_at')
    list_filter = ('purpose',)
    search_fields = ('phone_number',)
    readonly_fields = ('phone_number', 'code', 'purpose', 'attempts', 'created_at', 'expires_at')

    def has_add_permission(self, request):
        return False
