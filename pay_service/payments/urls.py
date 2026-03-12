from django.urls import path
from .views import PaymentCreateView, PaymentDetailView, PaymentConfirmView, PaymentRefundView

urlpatterns = [
    path('payments/create/', PaymentCreateView.as_view(), name='payment-create'),
    path('payments/<int:order_id>/', PaymentDetailView.as_view(), name='payment-detail'),
    path('payments/<int:payment_id>/confirm/', PaymentConfirmView.as_view(), name='payment-confirm'),
    path('payments/<int:payment_id>/refund/', PaymentRefundView.as_view(), name='payment-refund'),
]
