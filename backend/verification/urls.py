from django.urls import path

from . import views

urlpatterns = [
    path('postal-code/', views.PostalAddressView.as_view(), name='postal-address'),
]
