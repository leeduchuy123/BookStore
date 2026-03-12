from django.urls import path
from .views import CustomerRegisterView, CustomerLoginView, CustomerProfileView

urlpatterns = [
    path('customers/register/', CustomerRegisterView.as_view(), name='customer-register'),
    path('customers/login/', CustomerLoginView.as_view(), name='customer-login'),
    path('customers/profile/', CustomerProfileView.as_view(), name='customer-profile'),
    path('customers/update/', CustomerProfileView.as_view(), name='customer-update'),
]
