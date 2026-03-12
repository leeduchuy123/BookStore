from django.db import models


class Shipment(models.Model):
    METHOD_CHOICES = [
        ('STANDARD', 'Standard'),
        ('EXPRESS', 'Express'),
        ('SAME_DAY', 'Same Day'),
    ]
    STATUS_CHOICES = [
        ('CREATED', 'Created'),
        ('PICKED_UP', 'Picked Up'),
        ('IN_TRANSIT', 'In Transit'),
        ('OUT_FOR_DELIVERY', 'Out for Delivery'),
        ('DELIVERED', 'Delivered'),
    ]

    order_id = models.PositiveIntegerField()
    method = models.CharField(max_length=20, choices=METHOD_CHOICES)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='CREATED')
    tracking_code = models.CharField(max_length=100, blank=True, default='')
    address = models.TextField()
    estimated_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Shipment #{self.id} — Order {self.order_id} [{self.status}]"

    class Meta:
        ordering = ['-created_at']
