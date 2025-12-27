"""
Commande pour tester la détection des retards et absences
"""
from django.core.management.base import BaseCommand
from dashboard.tasks import detect_late_arrivals, detect_absences, schedule_daily_tasks


class Command(BaseCommand):
    help = 'Teste la détection automatique des retards et absences'

    def add_arguments(self, parser):
        parser.add_argument(
            '--task',
            type=str,
            choices=['late', 'absences', 'both', 'schedule'],
            default='both',
            help='Quelle tâche exécuter: late (retards), absences, both (les deux), ou schedule (programmer les tâches)',
        )

    def handle(self, *args, **options):
        task = options['task']
        
        self.stdout.write(self.style.WARNING('🔍 Démarrage des tests VisionTrack'))
        self.stdout.write('')
        
        if task in ['late', 'both']:
            self.stdout.write('⏰ Détection des retards...')
            try:
                count = detect_late_arrivals()
                self.stdout.write(self.style.SUCCESS(f'✅ {count} retard(s) détecté(s)'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'❌ Erreur: {e}'))
            self.stdout.write('')
        
        if task in ['absences', 'both']:
            self.stdout.write('❌ Détection des absences...')
            try:
                count = detect_absences()
                self.stdout.write(self.style.SUCCESS(f'✅ {count} absence(s) détectée(s)'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'❌ Erreur: {e}'))
            self.stdout.write('')
        
        if task == 'schedule':
            self.stdout.write('📅 Programmation des tâches quotidiennes...')
            try:
                schedule_daily_tasks()
                self.stdout.write(self.style.SUCCESS('✅ Tâches programmées (10h00 et 10h15 chaque jour)'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'❌ Erreur: {e}'))
            self.stdout.write('')
        
        self.stdout.write(self.style.SUCCESS('🎉 Tests terminés'))
