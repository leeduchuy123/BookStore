from django.urls import path
from .views import DashboardView, RevenueReportView, UserManagementView

urlpatterns = [
    path('manager/dashboard/', DashboardView.as_view(), name='manager-dashboard'),
    path('manager/reports/revenue/', RevenueReportView.as_view(), name='manager-revenue'),
    path('manager/users/', UserManagementView.as_view(), name='manager-users'),
    path('manager/users/<int:user_id>/', UserManagementView.as_view(), name='manager-user-delete'),
]
