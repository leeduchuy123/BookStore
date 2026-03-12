from django.db import models


class UserInteraction(models.Model):
    ACTION_CHOICES = [
        ('view', 'View'),
        ('cart', 'Added to Cart'),
        ('purchase', 'Purchased'),
        ('review', 'Reviewed'),
    ]

    customer_id = models.PositiveIntegerField()
    book_id = models.PositiveIntegerField()
    action_type = models.CharField(max_length=20, choices=ACTION_CHOICES)
    weight = models.FloatField(default=1.0)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Interaction: customer {self.customer_id} → book {self.book_id} [{self.action_type}]"

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['customer_id']),
            models.Index(fields=['book_id']),
        ]
