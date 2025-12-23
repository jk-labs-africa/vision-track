"""
URL configuration pour l'application Companies
"""
from django.urls import path
from django.views.generic import TemplateView

app_name = 'companies'

urlpatterns = [
    # Dashboard principal
    path('', TemplateView.as_view(template_name='cloud/dashboard.html'), name='dashboard'),
]
