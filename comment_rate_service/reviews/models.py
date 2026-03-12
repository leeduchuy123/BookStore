from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class Review(models.Model):
    customer_id = models.PositiveIntegerField()
    book_id = models.PositiveIntegerField()
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Review by customer {self.customer_id} on book {self.book_id} — {self.rating}★"

    class Meta:
        ordering = ['-created_at']
        unique_together = ['customer_id', 'book_id']
