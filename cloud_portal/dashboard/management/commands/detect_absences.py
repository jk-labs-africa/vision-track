"""
Commande Django pour détecter les absences quotidiennes
Usage: python manage.py detect_absences
"""
from django.core.management.base import BaseCommand
from dashboard.tasks import detect_absences_today


class Command(BaseCommand):
    help = 'Détecte les absences du jour et envoie les notifications'
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔍 Démarrage de la détection des absences...'))
        
        count = detect_absences_today()
        
        if count > 0:
            self.stdout.write(
                self.style.WARNING(f'❌ {count} absence(s) détectée(s) et notifiée(s)')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('✅ Aucune absence détectée aujourd\'hui')
            )
