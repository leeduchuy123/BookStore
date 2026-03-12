import jwt
import datetime
import requests as http_requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Customer
from .serializers import CustomerSerializer, CustomerRegisterSerializer, CustomerLoginSerializer

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from utils.auth import InternalAuthMixin

CART_SERVICE_URL = os.getenv('CART_SERVICE_URL', 'http://cart-service:8006')


def _make_jwt(customer):
    payload = {
        'user_id': customer.id,
        'role': 'customer',
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=7),
        'iat': datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm='HS256')


def _create_cart_for_customer(customer_id):
    """Call cart-service to create a cart for newly registered customer."""
    try:
        http_requests.post(
            f'{CART_SERVICE_URL}/carts/create/',
            json={'customer_id': customer_id},
            headers={
                'X-Internal-Service': 'customer-service',
                'X-Internal-Secret': settings.INTERNAL_SECRET,
            },
            timeout=5,
        )
    except Exception:
        pass  # Cart creation is best-effort; don't fail registration


class CustomerRegisterView(APIView):
    """POST /customers/register/ — public endpoint"""

    def post(self, request):
        ser = CustomerRegisterSerializer(data=request.data)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)
        data = ser.validated_data
        if Customer.objects.filter(email=data['email']).exists():
            return Response({'error': 'Email already registered'}, status=status.HTTP_400_BAD_REQUEST)
        customer = Customer(
            name=data['name'],
            email=data['email'],
            address=data.get('address', ''),
            phone=data.get('phone', ''),
        )
        customer.set_password(data['password'])
        customer.save()
        _create_cart_for_customer(customer.id)
        return Response({
            'customer': CustomerSerializer(customer).data,
            'token': _make_jwt(customer),
        }, status=status.HTTP_201_CREATED)


class CustomerLoginView(APIView):
    """POST /customers/login/ — public endpoint"""

    def post(self, request):
        ser = CustomerLoginSerializer(data=request.data)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)
        try:
            customer = Customer.objects.get(email=ser.validated_data['email'], is_active=True)
        except Customer.DoesNotExist:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
        if not customer.check_password(ser.validated_data['password']):
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
        return Response({'token': _make_jwt(customer), 'customer': CustomerSerializer(customer).data})


class CustomerProfileView(InternalAuthMixin, APIView):
    """GET /customers/profile/ — requires X-User-Id header"""

    def get(self, request):
        customer_id = self.get_current_user_id(request)
        try:
            customer = Customer.objects.get(id=customer_id)
            return Response(CustomerSerializer(customer).data)
        except Customer.DoesNotExist:
            return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request):
        customer_id = self.get_current_user_id(request)
        try:
            customer = Customer.objects.get(id=customer_id)
        except Customer.DoesNotExist:
            return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)
        ser = CustomerSerializer(customer, data=request.data, partial=True)
        if ser.is_valid():
            ser.save()
            return Response(ser.data)
        return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)
