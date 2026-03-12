import uuid
import datetime
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Shipment
from .serializers import ShipmentSerializer

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from utils.auth import InternalAuthMixin, validate_internal_request

STATUS_TRANSITIONS = ['CREATED', 'PICKED_UP', 'IN_TRANSIT', 'OUT_FOR_DELIVERY', 'DELIVERED']


class ShipmentCreateView(APIView):
    """POST /shipments/create/ — [INTERNAL] from order-service"""

    def post(self, request):
        validate_internal_request(request)
        method = request.data.get('method', 'STANDARD')
        order_id = request.data.get('order_id')
        address = request.data.get('address', '')
        days_map = {'STANDARD': 5, 'EXPRESS': 2, 'SAME_DAY': 0}
        estimated = datetime.date.today() + datetime.timedelta(days=days_map.get(method, 5))
        shipment = Shipment.objects.create(
            order_id=order_id,
            method=method,
            address=address,
            tracking_code=f"GHN{str(uuid.uuid4())[:6].upper()}",
            estimated_date=estimated,
        )
        return Response(ShipmentSerializer(shipment).data, status=status.HTTP_201_CREATED)


class ShipmentDetailView(InternalAuthMixin, APIView):
    """GET /shipments/<order_id>/"""

    def get(self, request, order_id):
        self.get_current_user_id(request)
        try:
            shipment = Shipment.objects.get(order_id=order_id)
            return Response(ShipmentSerializer(shipment).data)
        except Shipment.DoesNotExist:
            return Response({'error': 'Shipment not found'}, status=404)


class ShipmentUpdateStatusView(InternalAuthMixin, APIView):
    """PUT /shipments/<id>/update-status/ — [staff]"""

    def put(self, request, shipment_id):
        self.require_role(request, 'staff', 'manager')
        try:
            shipment = Shipment.objects.get(id=shipment_id)
        except Shipment.DoesNotExist:
            return Response({'error': 'Shipment not found'}, status=404)
        new_status = request.data.get('status')
        if new_status not in [s[0] for s in Shipment.STATUS_CHOICES]:
            return Response({'error': f'Invalid status. Choices: {[s[0] for s in Shipment.STATUS_CHOICES]}'}, status=400)
        shipment.status = new_status
        shipment.save()
        return Response(ShipmentSerializer(shipment).data)
