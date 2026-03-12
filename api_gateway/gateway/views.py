import jwt
import requests as http_requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from django.http import StreamingHttpResponse
import logging

logger = logging.getLogger(__name__)

# ── Service routing table ────────────────────────────────────────────────────
ROUTE_MAP = {
    '/api/staff':     'http://staff-service:8001',
    '/api/manager':   'http://manager-service:8002',
    '/api/customer':  'http://customer-service:8003',
    '/api/catalog':   'http://catalog-service:8004',
    '/api/books':     'http://book-service:8005',
    '/api/cart':      'http://cart-service:8006',
    '/api/orders':    'http://order-service:8007',
    '/api/shipping':  'http://ship-service:8008',
    '/api/payment':   'http://pay-service:8009',
    '/api/reviews':   'http://comment-rate-service:8010',
    '/api/recommend': 'http://recommender-ai-service:8011',
}

# ── Public paths (no JWT required) ──────────────────────────────────────────
PUBLIC_PATHS = [
    '/api/customer/customers/register/',
    '/api/customer/customers/login/',
    '/api/staff/staff/login/',
    '/api/books/api/books/',        # GET list — public
    '/api/catalog/catalog/',        # GET list — public
    '/api/reviews/reviews/book/',   # GET book reviews — public
    '/api/recommend/recommend/trending/',
    '/api/recommend/recommend/similar/',
]


def _is_public(path, method):
    """Allow GET requests to public paths without JWT."""
    for pub in PUBLIC_PATHS:
        if path.startswith(pub):
            if method == 'GET':
                return True
    return False


class ProxyView(APIView):
    """
    API Gateway proxy:
      1. Resolve target service
      2. Validate JWT (skip public paths)
      3. Inject X-User-Id, X-User-Role trusted headers
      4. Forward request to downstream service
    """
    authentication_classes = []
    permission_classes = []

    def dispatch(self, request, path='', **kwargs):
        full_path = f'/api/{path}'

        # 1. Resolve target service
        target_base = self._resolve_service(full_path)
        if not target_base:
            return Response({'error': f'Route not found: {full_path}'}, status=404)

        # 2. Build forwarded headers
        forwarded_headers = {
            'Content-Type': request.content_type or 'application/json',
        }

        # 3. Validate JWT (skip public paths)
        if not _is_public(full_path, request.method):
            auth_header = request.META.get('HTTP_AUTHORIZATION', '')
            if not auth_header.startswith('Bearer '):
                return Response({'error': 'Authentication required. Provide Bearer token.'}, status=401)

            token = auth_header.split(' ', 1)[1]
            try:
                payload = jwt.decode(
                    token,
                    settings.JWT_SECRET_KEY,
                    algorithms=['HS256']
                )
                # Inject trusted identity — do NOT forward original JWT
                forwarded_headers['X-User-Id'] = str(payload['user_id'])
                forwarded_headers['X-User-Role'] = payload.get('role', '')
            except jwt.ExpiredSignatureError:
                return Response({'error': 'Token expired'}, status=401)
            except jwt.InvalidTokenError:
                return Response({'error': 'Invalid token'}, status=401)

        # 4. Proxy request
        target_url = f"{target_base}{full_path}"
        try:
            resp = http_requests.request(
                method=request.method,
                url=target_url,
                headers=forwarded_headers,
                data=request.body,
                params=request.GET,
                timeout=10,
            )
            try:
                return Response(resp.json(), status=resp.status_code)
            except Exception:
                return Response({'raw': resp.text}, status=resp.status_code)
        except http_requests.ConnectionError:
            return Response({'error': f'Service unavailable: {target_base}'}, status=503)
        except http_requests.Timeout:
            return Response({'error': 'Service timeout'}, status=504)

    def _resolve_service(self, path: str):
        for prefix, base_url in ROUTE_MAP.items():
            if path.startswith(prefix):
                return base_url
        return None
