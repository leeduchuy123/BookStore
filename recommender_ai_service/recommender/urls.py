from django.urls import path
from .views import RecommendView, TrendingView, SimilarBooksView, LogInteractionView

urlpatterns = [
    path('recommend/', RecommendView.as_view(), name='recommend'),
    path('recommend/trending/', TrendingView.as_view(), name='recommend-trending'),
    path('recommend/similar/<int:book_id>/', SimilarBooksView.as_view(), name='recommend-similar'),
    path('recommend/interactions/', LogInteractionView.as_view(), name='recommend-interactions'),
]
