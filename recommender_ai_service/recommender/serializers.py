from rest_framework import serializers
from .models import UserInteraction


class UserInteractionSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserInteraction
        fields = ['id', 'customer_id', 'book_id', 'action_type', 'weight', 'timestamp']
        read_only_fields = ['id', 'timestamp']
