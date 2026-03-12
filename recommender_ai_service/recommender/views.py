import requests as http_requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import UserInteraction
from .serializers import UserInteractionSerializer

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from utils.auth import InternalAuthMixin, validate_internal_request

BOOK_SERVICE_URL = os.getenv('BOOK_SERVICE_URL', 'http://book-service:8005')


class RecommendView(InternalAuthMixin, APIView):
    """GET /recommend/ — personalised recommendations for current customer"""

    def get(self, request):
        customer_id = self.get_current_user_id(request)
        # Simple collaborative filter stub: return top 10 books customer has NOT interacted with
        interacted_books = set(
            UserInteraction.objects.filter(customer_id=customer_id)
            .values_list('book_id', flat=True)
        )
        # Fallback: just return trending
        return Response({
            'customer_id': customer_id,
            'recommendations': [],
            'note': 'Personalised recommendations require more interaction data.',
        })


class TrendingView(APIView):
    """GET /recommend/trending/ — public: most interacted books"""

    def get(self, request):
        from django.db.models import Count, Sum
        trending = (
            UserInteraction.objects
            .values('book_id')
            .annotate(score=Sum('weight'))
            .order_by('-score')[:10]
        )
        return Response(list(trending))


class SimilarBooksView(APIView):
    """GET /recommend/similar/<book_id>/ — public: books similar to given (stub)"""

    def get(self, request, book_id):
        from django.db.models import Count
        # customers who also interacted with this book
        customer_ids = (
            UserInteraction.objects
            .filter(book_id=book_id)
            .values_list('customer_id', flat=True)
        )
        similar_books = (
            UserInteraction.objects
            .filter(customer_id__in=customer_ids)
            .exclude(book_id=book_id)
            .values('book_id')
            .annotate(score=Count('book_id'))
            .order_by('-score')[:10]
        )
        return Response({'book_id': book_id, 'similar': list(similar_books)})


class LogInteractionView(APIView):
    """POST /recommend/interactions/ — [INTERNAL] log user interaction"""

    def post(self, request):
        validate_internal_request(request)
        ser = UserInteractionSerializer(data=request.data)
        if ser.is_valid():
            ser.save()
            return Response(ser.data, status=status.HTTP_201_CREATED)
        return Response(ser.errors, status=400)
