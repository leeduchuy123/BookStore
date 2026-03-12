from django.db import models


class Cart(models.Model):
    """Shopping cart owned by a customer (identity from X-User-Id header)."""
    customer_id = models.PositiveIntegerField(unique=True)  # from customer-service
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart #{self.id} — customer {self.customer_id}"

    class Meta:
        ordering = ['-created_at']


class CartItem(models.Model):
    """An item in a shopping cart."""
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    book_id = models.PositiveIntegerField()       # ID from book-service
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"CartItem {self.id} — Book {self.book_id} x {self.quantity}"

    class Meta:
        unique_together = ['cart', 'book_id']
