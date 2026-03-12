from rest_framework import serializers
from .models import Shipment


class ShipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipment
        fields = ['id', 'order_id', 'method', 'status', 'tracking_code', 'address', 'estimated_date', 'created_at', 'updated_at']
        read_only_fields = ['id', 'status', 'tracking_code', 'created_at', 'updated_at']
