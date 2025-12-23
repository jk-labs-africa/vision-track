"""
Configuration de l'application Companies
"""
from django.apps import AppConfig


class CompaniesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'cloud_portal.companies'
    verbose_name = 'Entreprises'
