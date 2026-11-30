from django.urls import path

from . import views

urlpatterns = [
    path('plans/', views.MyPlansView.as_view(), name='my-plans'),
    path('plans/<str:kind>/', views.PlanCreateView.as_view(), name='plan-create'),
    path('plans/bank/<int:pk>/documents/', views.DocumentCreateView.as_view(), name='document-create'),
    path('credit/', views.MyCreditView.as_view(), name='my-credit'),
    path('payments/', views.MyPaymentsView.as_view(), name='my-payments'),
    path('admin/plans/', views.AdminPlansView.as_view(), name='admin-plans'),
    path('admin/plans/<str:kind>/<int:pk>/', views.AdminPlanUpdateView.as_view(), name='admin-plan-update'),
    path('admin/payments/', views.AdminPaymentListView.as_view(), name='admin-payments'),
    path('admin/installments/', views.AdminInstallmentListView.as_view(), name='admin-installments'),
    path('admin/installments/<int:pk>/', views.AdminInstallmentUpdateView.as_view(), name='admin-installment-update'),
]
