from django.shortcuts import render
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.views import APIView
import requests
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from utils.auth import InternalAuthMixin, validate_internal_request
from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemSerializer

BOOK_SERVICE_URL = os.getenv('BOOK_SERVICE_URL', 'http://book-service:8005')


def _get_book_info(book_id):
    """Fetch book details from book-service."""
    try:
        resp = requests.get(f'{BOOK_SERVICE_URL}/api/books/{book_id}/', timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException:
        pass
    return None


def _get_all_books():
    """Fetch all books from book-service."""
    try:
        resp = requests.get(f'{BOOK_SERVICE_URL}/api/books/', timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException:
        pass
    return []


# ──────────────────────────── Internal Endpoints ─────────────────────────────

class CartCreateView(APIView):
    """
    POST /carts/create/
    [INTERNAL] Called by customer-service after registration.
    Requires X-Internal-Secret header.
    """

    def post(self, request):
        validate_internal_request(request)
        customer_id = request.data.get('customer_id')
        if not customer_id:
            return Response({'error': 'customer_id required'}, status=status.HTTP_400_BAD_REQUEST)
        cart, created = Cart.objects.get_or_create(customer_id=customer_id)
        return Response(CartSerializer(cart).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class CartClearView(InternalAuthMixin, APIView):
    """
    DELETE /carts/clear/
    [INTERNAL] Called by order-service after checkout.
    Requires X-Internal-Secret header.
    """

    def delete(self, request):
        validate_internal_request(request)
        customer_id = request.data.get('customer_id')
        if not customer_id:
            return Response({'error': 'customer_id required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            cart = Cart.objects.get(customer_id=customer_id)
            cart.items.all().delete()
            return Response({'message': 'Cart cleared'})
        except Cart.DoesNotExist:
            return Response({'error': 'Cart not found'}, status=status.HTTP_404_NOT_FOUND)


# ──────────────────────────── Customer Endpoints ─────────────────────────────

class CartDetailView(InternalAuthMixin, APIView):
    """GET /carts/ — get current customer's cart."""

    def get(self, request):
        customer_id = self.get_current_user_id(request)
        cart, _ = Cart.objects.get_or_create(customer_id=customer_id)
        return Response(CartSerializer(cart).data)


class CartItemAddView(InternalAuthMixin, APIView):
    """POST /carts/items/ — add a book to the cart."""

    def post(self, request):
        customer_id = self.get_current_user_id(request)
        book_id = request.data.get('book_id')
        quantity = int(request.data.get('quantity', 1))

        if not book_id:
            return Response({'error': 'book_id required'}, status=status.HTTP_400_BAD_REQUEST)

        book_info = _get_book_info(book_id)
        if not book_info:
            return Response({'error': 'Book not found'}, status=status.HTTP_404_NOT_FOUND)

        cart, _ = Cart.objects.get_or_create(customer_id=customer_id)
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            book_id=book_id,
            defaults={'quantity': quantity, 'unit_price': book_info['price']}
        )
        if not created:
            cart_item.quantity += quantity
            cart_item.save()

        return Response({
            'message': f'Added "{book_info["title"]}" to cart',
            'item': CartItemSerializer(cart_item).data
        }, status=status.HTTP_201_CREATED)


class CartItemUpdateView(InternalAuthMixin, APIView):
    """PUT /carts/items/<item_id>/ — update quantity."""

    def put(self, request, item_id):
        self.get_current_user_id(request)  # auth check
        try:
            cart_item = CartItem.objects.get(id=item_id)
        except CartItem.DoesNotExist:
            return Response({'error': 'Item not found'}, status=status.HTTP_404_NOT_FOUND)

        quantity = int(request.data.get('quantity', 1))
        if quantity < 1:
            cart_item.delete()
            return Response({'message': 'Item removed'})
        cart_item.quantity = quantity
        cart_item.save()
        return Response(CartItemSerializer(cart_item).data)


class CartItemDeleteView(InternalAuthMixin, APIView):
    """DELETE /carts/items/<item_id>/ — remove item."""

    def delete(self, request, item_id):
        self.get_current_user_id(request)  # auth check
        try:
            CartItem.objects.get(id=item_id).delete()
            return Response({'message': 'Item removed'})
        except CartItem.DoesNotExist:
            return Response({'error': 'Item not found'}, status=status.HTTP_404_NOT_FOUND)


# ──────────────────────────── Template Views ─────────────────────────────────

def cart_page(request):
    """Render cart page (development UI)."""
    # Fake customer_id=1 for dev UI only
    cart, _ = Cart.objects.get_or_create(customer_id=1)
    cart_items = []
    total_price = 0
    for item in cart.items.all():
        item_data = {
            'id': item.id,
            'book_id': item.book_id,
            'title': f'Book #{item.book_id}',
            'price': float(item.unit_price),
            'quantity': item.quantity,
            'subtotal': float(item.unit_price) * item.quantity,
        }
        cart_items.append(item_data)
        total_price += item_data['subtotal']
    return render(request, 'cart/cart_view.html', {
        'cart_items': cart_items,
        'total_price': total_price,
        'total_items': sum(i['quantity'] for i in cart_items),
    })


def book_list_page(request):
    """Render book list page for adding to cart (development UI)."""
    books = _get_all_books()
    return render(request, 'cart/book_list.html', {'books': books})
