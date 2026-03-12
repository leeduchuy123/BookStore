from django.urls import path
from .views import CheckoutView, OrderListView, OrderDetailView, OrderVerifyView

urlpatterns = [
    path('orders/checkout/', CheckoutView.as_view(), name='order-checkout'),
    path('orders/', OrderListView.as_view(), name='order-list'),
    path('orders/<int:order_id>/', OrderDetailView.as_view(), name='order-detail'),
    path('orders/<int:order_id>/cancel/', OrderDetailView.as_view(), name='order-cancel'),
    path('orders/verify/', OrderVerifyView.as_view(), name='order-verify'),
]
