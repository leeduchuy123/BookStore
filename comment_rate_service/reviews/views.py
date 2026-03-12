import requests as http_requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Review
from .serializers import ReviewSerializer

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from utils.auth import InternalAuthMixin, validate_internal_request

ORDER_SERVICE_URL = os.getenv('ORDER_SERVICE_URL', 'http://order-service:8007')


def _has_purchased(customer_id, book_id):
    try:
        resp = http_requests.get(
            f'{ORDER_SERVICE_URL}/orders/verify/',
            params={'customer_id': customer_id, 'book_id': book_id},
            headers={
                'X-Internal-Service': 'comment-service',
                'X-Internal-Secret': settings.INTERNAL_SECRET,
            },
            timeout=5,
        )
        return resp.status_code == 200 and resp.json().get('has_purchased', False)
    except Exception:
        return False


class ReviewCreateView(InternalAuthMixin, APIView):
    """POST /reviews/ — must have purchased the book"""

    def post(self, request):
        customer_id = self.get_current_user_id(request)
        book_id = request.data.get('book_id')
        if not _has_purchased(customer_id, book_id):
            return Response({'error': 'Bạn chưa mua sách này'}, status=status.HTTP_403_FORBIDDEN)
        data = {**request.data, 'customer_id': customer_id}
        ser = ReviewSerializer(data=data)
        if ser.is_valid():
            review = ser.save(customer_id=customer_id)
            return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)
        return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)


class BookReviewListView(APIView):
    """GET /reviews/book/<book_id>/ — public"""

    def get(self, request, book_id):
        reviews = Review.objects.filter(book_id=book_id)
        return Response(ReviewSerializer(reviews, many=True).data)


class MyReviewsView(InternalAuthMixin, APIView):
    """GET /reviews/ — current customer's reviews"""

    def get(self, request):
        customer_id = self.get_current_user_id(request)
        reviews = Review.objects.filter(customer_id=customer_id)
        return Response(ReviewSerializer(reviews, many=True).data)


class ReviewDetailView(InternalAuthMixin, APIView):
    """PUT/DELETE /reviews/<id>/"""

    def put(self, request, review_id):
        customer_id = self.get_current_user_id(request)
        try:
            review = Review.objects.get(id=review_id, customer_id=customer_id)
        except Review.DoesNotExist:
            return Response({'error': 'Review not found'}, status=404)
        ser = ReviewSerializer(review, data=request.data, partial=True)
        if ser.is_valid():
            ser.save()
            return Response(ser.data)
        return Response(ser.errors, status=400)

    def delete(self, request, review_id):
        customer_id = self.get_current_user_id(request)
        try:
            Review.objects.get(id=review_id, customer_id=customer_id).delete()
            return Response({'message': 'Review deleted'})
        except Review.DoesNotExist:
            return Response({'error': 'Review not found'}, status=404)
