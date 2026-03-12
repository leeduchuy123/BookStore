from django.urls import path
from .views import ShipmentCreateView, ShipmentDetailView, ShipmentUpdateStatusView

urlpatterns = [
    path('shipments/create/', ShipmentCreateView.as_view(), name='shipment-create'),
    path('shipments/<int:order_id>/', ShipmentDetailView.as_view(), name='shipment-detail'),
    path('shipments/<int:shipment_id>/update-status/', ShipmentUpdateStatusView.as_view(), name='shipment-update-status'),
]
