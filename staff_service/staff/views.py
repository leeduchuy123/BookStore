import jwt
import datetime
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Staff
from .serializers import StaffSerializer, StaffLoginSerializer

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from utils.auth import InternalAuthMixin


def _make_jwt(staff):
    payload = {
        'user_id': staff.id,
        'role': staff.role,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=1),
        'iat': datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm='HS256')


class StaffLoginView(APIView):
    """POST /staff/login/ — returns JWT with role: staff or manager"""

    def post(self, request):
        ser = StaffLoginSerializer(data=request.data)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)
        try:
            staff = Staff.objects.get(email=ser.validated_data['email'], is_active=True)
        except Staff.DoesNotExist:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
        if not staff.check_password(ser.validated_data['password']):
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
        return Response({'token': _make_jwt(staff), 'staff': StaffSerializer(staff).data})


class StaffProfileView(InternalAuthMixin, APIView):
    """GET /staff/profile/ — read X-User-Id from header"""

    def get(self, request):
        user_id = self.get_current_user_id(request)
        try:
            staff = Staff.objects.get(id=user_id)
            return Response(StaffSerializer(staff).data)
        except Staff.DoesNotExist:
            return Response({'error': 'Staff not found'}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request):
        user_id = self.get_current_user_id(request)
        try:
            staff = Staff.objects.get(id=user_id)
        except Staff.DoesNotExist:
            return Response({'error': 'Staff not found'}, status=status.HTTP_404_NOT_FOUND)
        ser = StaffSerializer(staff, data=request.data, partial=True)
        if ser.is_valid():
            ser.save()
            return Response(ser.data)
        return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)
