from django.urls import path

from .views import (
    OTPLoginView,
    PasswordLoginView,
    PhoneChangeView,
    ProfileView,
    SendOTPView,
    SetPasswordView,
    TokenRefreshView,
)

urlpatterns = [
    path('otp/send/', SendOTPView.as_view(), name='otp-send'),
    path('otp/login/', OTPLoginView.as_view(), name='otp-login'),
    path('otp/set-password/', SetPasswordView.as_view(), name='otp-set-password'),
    path('token/', PasswordLoginView.as_view(), name='token-obtain'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('me/', ProfileView.as_view(), name='profile'),
    path('me/phone/', PhoneChangeView.as_view(), name='phone-change'),
]
