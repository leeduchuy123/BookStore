from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied
from django.db.models import Q
from .models import Book
from .serializers import BookSerializer

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from utils.auth import InternalAuthMixin


class BookViewSet(InternalAuthMixin, viewsets.ModelViewSet):
    """
    ViewSet for Book resource.
    - GET (list/detail): public
    - POST/PUT/PATCH: staff or manager only
    - DELETE: manager only
    """
    queryset = Book.objects.all()
    serializer_class = BookSerializer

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
        self.require_role(request, 'manager')
        return super().destroy(request, *args, **kwargs)


class BookSearchView(APIView):
    """GET /books/search/?q=<query> — public search by title/author."""

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        if not q:
            return Response({'error': 'Query parameter "q" is required'}, status=400)
        books = Book.objects.filter(
            Q(title__icontains=q) | Q(author__icontains=q)
        )
        return Response(BookSerializer(books, many=True).data)


def book_list_view(request):
    """Render the book list page."""
    books = Book.objects.all()
    return render(request, 'books/book_list.html', {'books': books})
