"""
URLs pour l'API Agent Local
"""
from django.urls import path
from . import views

app_name = 'api'

urlpatterns = [
    # Synchronisation des données
    path('sync/employees/', views.sync_employees, name='sync-employees'),
    path('log/attendance/', views.log_attendance, name='log-attendance'),
    path('sync/batch/', views.sync_batch, name='sync-batch'),
    
    # Gestion des agents
    path('agent/register/', views.register_agent, name='register-agent'),
    path('agent/heartbeat/', views.agent_heartbeat, name='agent-heartbeat'),
    
    # Informations
    path('company/info/', views.company_info, name='company-info'),
    path('attendance/next-type/', views.next_attendance_type, name='next-attendance-type'),
    path('health/', views.health_check, name='health-check'),
]
