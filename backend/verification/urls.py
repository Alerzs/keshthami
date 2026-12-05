from django.urls import path

from . import views

urlpatterns = [
    path('identity/', views.IdentityView.as_view(), name='identity'),
    path('credit-report/<int:plan_id>/consent/', views.CreditConsentView.as_view(), name='credit-consent'),
    path('credit-report/<int:plan_id>/', views.CreditReportView.as_view(), name='credit-report'),
]
