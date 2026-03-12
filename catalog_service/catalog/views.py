from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, viewsets
from .models import Category, Genre
from .serializers import CategorySerializer, GenreSerializer

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from utils.auth import InternalAuthMixin


class CategoryViewSet(InternalAuthMixin, viewsets.ModelViewSet):
    """
    GET  /catalog/categories/  — public
    POST /catalog/categories/  — staff/manager only
    PUT/DELETE                 — staff/manager only
    """
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def create(self, request, *args, **kwargs):
        self.require_role(request, 'staff', 'manager')
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        self.require_role(request, 'staff', 'manager')
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        self.require_role(request, 'staff', 'manager')
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        self.require_role(request, 'staff', 'manager')
        return super().destroy(request, *args, **kwargs)
