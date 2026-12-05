from django.urls import path

from . import views

urlpatterns = [
    path('identity/', views.IdentityView.as_view(), name='identity'),
    path('macna/<int:plan_id>/', views.MacnaView.as_view(), name='macna'),
]
