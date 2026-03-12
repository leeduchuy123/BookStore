from django.urls import path
from . import views

urlpatterns = [
    # ── Template views (dev UI) ──────────────────────────────────
    path('', views.book_list_page, name='book-list'),
    path('cart/', views.cart_page, name='cart-page'),

    # ── Internal endpoints (called by other services) ────────────
    path('carts/create/', views.CartCreateView.as_view(), name='cart-create'),
    path('carts/clear/', views.CartClearView.as_view(), name='cart-clear'),

    # ── Customer endpoints (behind API Gateway) ──────────────────
    path('carts/', views.CartDetailView.as_view(), name='cart-detail'),
    path('carts/items/', views.CartItemAddView.as_view(), name='cart-item-add'),
    path('carts/items/<int:item_id>/', views.CartItemUpdateView.as_view(), name='cart-item-update'),
    path('carts/items/<int:item_id>/delete/', views.CartItemDeleteView.as_view(), name='cart-item-delete'),
]
