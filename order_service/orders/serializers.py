from rest_framework import serializers
from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['id', 'book_id', 'quantity', 'price']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'customer_id', 'status', 'total_price',
            'payment_method', 'ship_method', 'address',
            'items', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'customer_id', 'total_price', 'status', 'created_at', 'updated_at']
