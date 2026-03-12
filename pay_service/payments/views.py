import uuid
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Payment
from .serializers import PaymentSerializer

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from utils.auth import InternalAuthMixin, validate_internal_request


class PaymentCreateView(APIView):
    """POST /payments/create/ — [INTERNAL] from order-service"""

    def post(self, request):
        validate_internal_request(request)
        method = request.data.get('method', 'COD')
        order_id = request.data.get('order_id')
        amount = request.data.get('amount', 0)
        payment = Payment.objects.create(
            order_id=order_id,
            method=method,
            amount=amount,
            transaction_id=str(uuid.uuid4())[:8].upper() if method != 'COD' else '',
        )
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class PaymentDetailView(InternalAuthMixin, APIView):
    """GET /payments/<order_id>/"""

    def get(self, request, order_id):
        self.get_current_user_id(request)
        try:
            payment = Payment.objects.get(order_id=order_id)
            return Response(PaymentSerializer(payment).data)
        except Payment.DoesNotExist:
            return Response({'error': 'Payment not found'}, status=404)


class PaymentConfirmView(InternalAuthMixin, APIView):
    """PUT /payments/<id>/confirm/ — [staff]"""

    def put(self, request, payment_id):
        self.require_role(request, 'staff', 'manager')
        try:
            payment = Payment.objects.get(id=payment_id)
            payment.status = 'PAID'
            payment.save()
            return Response(PaymentSerializer(payment).data)
        except Payment.DoesNotExist:
            return Response({'error': 'Payment not found'}, status=404)


class PaymentRefundView(InternalAuthMixin, APIView):
    """PUT /payments/<id>/refund/"""

    def put(self, request, payment_id):
        self.get_current_user_id(request)
        try:
            payment = Payment.objects.get(id=payment_id)
            payment.status = 'REFUNDED'
            payment.save()
            return Response(PaymentSerializer(payment).data)
        except Payment.DoesNotExist:
            return Response({'error': 'Payment not found'}, status=404)
