"""
URLs pour le dashboard client
"""
from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # Authentification
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Dashboard
    path('', views.dashboard_home, name='home'),
    path('employees/', views.employees_list, name='employees'),
    path('employees/create/', views.employee_create, name='employee_create'),
    path('employees/<uuid:employee_id>/update/', views.employee_update, name='employee_update'),
    path('employees/<uuid:employee_id>/delete/', views.employee_delete, name='employee_delete'),
    path('employees/<uuid:employee_id>/toggle/', views.employee_toggle_status, name='employee_toggle'),
    path('attendance/', views.attendance_list, name='attendance'),
    path('attendance/export/csv/', views.export_attendance_csv, name='export_csv'),
    path('attendance/export/pdf/', views.export_attendance_pdf, name='export_pdf'),
    path('absences/', views.absences_list, name='absences'),
    path('absences/justify/', views.justify_absence, name='justify_absence'),
    path('schedules/', views.schedules_list, name='schedules'),
    path('settings/', views.settings_view, name='settings'),
    path('profile/', views.profile_view, name='profile'),
]
