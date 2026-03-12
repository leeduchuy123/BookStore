from django.urls import path, re_path
from gateway.views import ProxyView

urlpatterns = [
    re_path(r'^api/(?P<path>.*)$', ProxyView.as_view(), name='proxy'),
]
