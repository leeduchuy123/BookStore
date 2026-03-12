"""
Shared auth utilities for BookStore Microservices.
Used by all downstream services — reads identity injected by API Gateway.
"""
from rest_framework.exceptions import PermissionDenied
from django.conf import settings


class InternalAuthMixin:
    """
    Downstream services trust headers injected by API Gateway.
    DO NOT use in public-facing endpoints.
    """

    def get_current_user_id(self, request) -> int:
        user_id = request.META.get('HTTP_X_USER_ID')
        if not user_id:
            raise PermissionDenied("Missing identity header: X-User-Id")
        try:
            return int(user_id)
        except ValueError:
            raise PermissionDenied("Invalid X-User-Id header")

    def get_current_user_role(self, request) -> str:
        return request.META.get('HTTP_X_USER_ROLE', '')

    def require_role(self, request, *allowed_roles):
        role = self.get_current_user_role(request)
        if role not in allowed_roles:
            raise PermissionDenied(f"Role '{role}' không có quyền thực hiện thao tác này.")
        return role


def validate_internal_request(request):
    """
    Validate inter-service calls via shared INTERNAL_SECRET.
    Raises PermissionDenied if the secret is missing or wrong.
    """
    service = request.META.get('HTTP_X_INTERNAL_SERVICE')
    secret = request.META.get('HTTP_X_INTERNAL_SECRET')
    if not service or not secret:
        raise PermissionDenied("Missing internal service headers")
    if secret != getattr(settings, 'INTERNAL_SECRET', ''):
        raise PermissionDenied("Invalid internal service secret")
    return service


INTERNAL_HEADERS_TEMPLATE = {
    'X-Internal-Service': '',   # set per caller
    'X-Internal-Secret': '',    # set from settings.INTERNAL_SECRET
}
