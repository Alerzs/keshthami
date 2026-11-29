from django.contrib.auth.forms import (
    AdminUserCreationForm,
    UserChangeForm as DjangoUserChangeForm,
    UsernameField,
)

from .models import User


class UserCreationForm(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ('username',)
        field_classes = {'username': UsernameField}


class UserChangeForm(DjangoUserChangeForm):
    class Meta:
        model = User
        fields = '__all__'
        field_classes = {'username': UsernameField}
