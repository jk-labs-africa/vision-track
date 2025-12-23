"""
URLs pour l'API Agent Local
"""
from django.urls import path
from . import views

app_name = 'api'

urlpatterns = [
    # Synchronisation des données
    path('v1/sync/employees/', views.sync_employees, name='sync-employees'),
    path('v1/log/attendance/', views.log_attendance, name='log-attendance'),
    path('v1/sync/batch/', views.sync_batch, name='sync-batch'),
    
    # Gestion des agents
    path('v1/agent/register/', views.register_agent, name='register-agent'),
    path('v1/agent/heartbeat/', views.agent_heartbeat, name='agent-heartbeat'),
    
    # Informations
    path('v1/company/info/', views.company_info, name='company-info'),
    path('v1/health/', views.health_check, name='health-check'),
]
