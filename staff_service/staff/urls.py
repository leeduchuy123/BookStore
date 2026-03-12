from django.urls import path
from .views import StaffLoginView, StaffProfileView

urlpatterns = [
    path('staff/login/', StaffLoginView.as_view(), name='staff-login'),
    path('staff/profile/', StaffProfileView.as_view(), name='staff-profile'),
    path('staff/profile/update/', StaffProfileView.as_view(), name='staff-profile-update'),
]
