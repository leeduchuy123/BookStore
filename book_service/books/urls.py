from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import BookViewSet, BookSearchView, book_list_view

router = DefaultRouter()
router.register(r'books', BookViewSet)

urlpatterns = [
    path('', book_list_view, name='book-list'),
    path('api/', include(router.urls)),
    path('api/books/search/', BookSearchView.as_view(), name='book-search'),
]
