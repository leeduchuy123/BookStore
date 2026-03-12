from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Manager, Report
from .serializers import ManagerSerializer, ReportSerializer

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from utils.auth import InternalAuthMixin


class DashboardView(InternalAuthMixin, APIView):
    """GET /manager/dashboard/ — manager only"""

    def get(self, request):
        self.require_role(request, 'manager')
        return Response({
            'message': 'Manager Dashboard',
            'stats': {
                'total_staff': 0,
                'total_customers': 0,
                'total_orders': 0,
            }
        })


class RevenueReportView(InternalAuthMixin, APIView):
    """GET /manager/reports/revenue/ — manager only"""

    def get(self, request):
        self.require_role(request, 'manager')
        reports = Report.objects.filter(report_type='revenue').order_by('-created_at')[:10]
        return Response(ReportSerializer(reports, many=True).data)


class UserManagementView(InternalAuthMixin, APIView):
    """GET/DELETE /manager/users/ — manager only. Stub: returns empty list."""

    def get(self, request):
        self.require_role(request, 'manager')
        return Response({'users': [], 'message': 'Connect to customer-service for real user data.'})

    def delete(self, request, user_id):
        self.require_role(request, 'manager')
        return Response({'message': f'User {user_id} deletion queued (inter-service call needed)'})
