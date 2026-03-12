from django.db import models


class Book(models.Model):
    """Model representing a book in the store."""
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True, default='')
    stock = models.PositiveIntegerField(default=0)
    category_id = models.PositiveIntegerField(null=True, blank=True)  # ref to catalog-service
    cover_image = models.URLField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} by {self.author}"

    class Meta:
        ordering = ['-created_at']
