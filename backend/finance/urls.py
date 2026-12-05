from django.urls import path

from . import views

urlpatterns = [
    path('plans/', views.MyPlansView.as_view(), name='my-plans'),
    path('plans/<str:kind>/', views.PlanCreateView.as_view(), name='plan-create'),
    path('plans/<str:kind>/<int:pk>/', views.PlanUpdateView.as_view(), name='plan-update'),
    path('plans/bank/<int:pk>/documents/', views.DocumentCreateView.as_view(), name='document-create'),
    path('plans/bank/<int:pk>/documents/<int:doc_id>/', views.DocumentDetailView.as_view(), name='document-detail'),
    path('summary/', views.MySummaryView.as_view(), name='my-summary'),
    path('admin/plans/<str:kind>/', views.AdminPlanListView.as_view(), name='admin-plans'),
    path('admin/plans/<str:kind>/<int:pk>/', views.AdminPlanUpdateView.as_view(), name='admin-plan-update'),
    path('admin/payments/', views.AdminPaymentListView.as_view(), name='admin-payments'),
    path('admin/installments/', views.AdminInstallmentListView.as_view(), name='admin-installments'),
    path('admin/installments/<int:pk>/', views.AdminInstallmentUpdateView.as_view(), name='admin-installment-update'),
]
