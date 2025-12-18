"""
URLs pour l'application core
"""
from django.urls import path
from . import views

urlpatterns = [
    # Pages principales
    path('', views.dashboard, name='dashboard'),
    path('employees/', views.employees_list, name='employees_list'),
    path('employees/create/', views.employee_create, name='employee_create'),
    path('employees/<int:employee_id>/', views.employee_detail, name='employee_detail'),
    path('attendances/', views.attendances_list, name='attendances_list'),
    path('camera/', views.camera_view, name='camera_view'),
    path('reports/', views.reports_view, name='reports_view'),
    
    # API endpoints
    path('api/attendance/register/', views.api_register_attendance, name='api_register_attendance'),
    path('api/statistics/', views.api_statistics, name='api_statistics'),
    path('api/camera/start/', views.api_start_camera, name='api_start_camera'),
    path('api/camera/stop/', views.api_stop_camera, name='api_stop_camera'),
    path('api/video-feed/', views.video_feed, name='video_feed'),
]
