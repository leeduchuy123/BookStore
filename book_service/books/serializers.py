from rest_framework import serializers
from .models import Book


class BookSerializer(serializers.ModelSerializer):
    """Serializer for Book model."""

    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'price', 'description',
            'stock', 'category_id', 'cover_image',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
