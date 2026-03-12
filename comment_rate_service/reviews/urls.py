from django.urls import path
from .views import ReviewCreateView, BookReviewListView, MyReviewsView, ReviewDetailView

urlpatterns = [
    path('reviews/', ReviewCreateView.as_view(), name='review-create'),
    path('reviews/book/<int:book_id>/', BookReviewListView.as_view(), name='book-reviews'),
    path('reviews/me/', MyReviewsView.as_view(), name='my-reviews'),
    path('reviews/<int:review_id>/', ReviewDetailView.as_view(), name='review-detail'),
]
