import uuid
import requests as http_requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Order, OrderItem
from .serializers import OrderSerializer

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from utils.auth import InternalAuthMixin, validate_internal_request

CART_SERVICE_URL = os.getenv('CART_SERVICE_URL', 'http://cart-service:8006')
PAY_SERVICE_URL = os.getenv('PAY_SERVICE_URL', 'http://pay-service:8009')
SHIP_SERVICE_URL = os.getenv('SHIP_SERVICE_URL', 'http://ship-service:8008')

INTERNAL_HEADERS = lambda: {
    'X-Internal-Service': 'order-service',
    'X-Internal-Secret': settings.INTERNAL_SECRET,
    'Content-Type': 'application/json',
}


class CheckoutView(InternalAuthMixin, APIView):
    """
    POST /orders/checkout/
    Orchestrates: cart → order → payment → shipment → clear cart
    """

    def post(self, request):
        customer_id = self.get_current_user_id(request)
        payment_method = request.data.get('payment_method', 'COD')
        ship_method = request.data.get('ship_method', 'STANDARD')
        address = request.data.get('address', '')

        # 1. Get cart
        cart_resp = http_requests.get(
            f'{CART_SERVICE_URL}/carts/',
            headers={'X-User-Id': str(customer_id), 'X-User-Role': 'customer'},
            timeout=5,
        )
        if cart_resp.status_code != 200:
            return Response({'error': 'Failed to fetch cart'}, status=503)
        cart_data = cart_resp.json()
        items = cart_data.get('items', [])
        if not items:
            return Response({'error': 'Cart is empty'}, status=400)

        total_price = cart_data.get('total_price', 0)

        # 2. Create Order + OrderItems
        order = Order.objects.create(
            customer_id=customer_id,
            total_price=total_price,
            payment_method=payment_method,
            ship_method=ship_method,
            address=address,
        )
        for item in items:
            OrderItem.objects.create(
                order=order,
                book_id=item['book_id'],
                quantity=item['quantity'],
                price=item.get('unit_price', 0),
            )

        # 3. Create Payment
        pay_resp = http_requests.post(
            f'{PAY_SERVICE_URL}/payments/create/',
            json={'order_id': order.id, 'method': payment_method, 'amount': str(total_price)},
            headers=INTERNAL_HEADERS(),
            timeout=5,
        )

        # 4. Create Shipment
        ship_resp = http_requests.post(
            f'{SHIP_SERVICE_URL}/shipments/create/',
            json={'order_id': order.id, 'method': ship_method, 'address': address},
            headers=INTERNAL_HEADERS(),
            timeout=5,
        )
        tracking_code = ship_resp.json().get('tracking_code', '') if ship_resp.status_code == 201 else ''

        # 5. Clear cart
        http_requests.delete(
            f'{CART_SERVICE_URL}/carts/clear/',
            json={'customer_id': customer_id},
            headers=INTERNAL_HEADERS(),
            timeout=5,
        )

        order.status = 'CONFIRMED'
        order.save()

        return Response({
            'order_id': order.id,
            'total_price': str(total_price),
            'payment_method': payment_method,
            'tracking_code': tracking_code,
            'status': 'CONFIRMED',
        }, status=status.HTTP_201_CREATED)


class OrderListView(InternalAuthMixin, APIView):
    """GET /orders/ — order history for current customer"""

    def get(self, request):
        customer_id = self.get_current_user_id(request)
        orders = Order.objects.filter(customer_id=customer_id)
        return Response(OrderSerializer(orders, many=True).data)


class OrderDetailView(InternalAuthMixin, APIView):
    """GET/PUT /orders/<id>/"""

    def get(self, request, order_id):
        self.get_current_user_id(request)
        try:
            order = Order.objects.get(id=order_id)
            return Response(OrderSerializer(order).data)
        except Order.DoesNotExist:
            return Response({'error': 'Order not found'}, status=404)

    def put(self, request, order_id):
        """PUT /orders/<id>/cancel/"""
        customer_id = self.get_current_user_id(request)
        try:
            order = Order.objects.get(id=order_id, customer_id=customer_id)
        except Order.DoesNotExist:
            return Response({'error': 'Order not found'}, status=404)
        if order.status not in ('PENDING', 'CONFIRMED'):
            return Response({'error': 'Cannot cancel order at this stage'}, status=400)
        order.status = 'CANCELLED'
        order.save()
        return Response(OrderSerializer(order).data)


class OrderVerifyView(APIView):
    """
    GET /orders/verify/?customer_id=&book_id=
    [INTERNAL] Used by comment-rate-service to verify purchase.
    """

    def get(self, request):
        validate_internal_request(request)
        customer_id = request.query_params.get('customer_id')
        book_id = request.query_params.get('book_id')
        has_purchased = OrderItem.objects.filter(
            order__customer_id=customer_id,
            book_id=book_id,
            order__status__in=['DELIVERED', 'CONFIRMED', 'SHIPPED'],
        ).exists()
        return Response({'has_purchased': has_purchased})
