"""
Tâches asynchrones pour Django-Q
"""
from django.utils import timezone
from django.core.mail import send_mail, EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
from datetime import datetime, time, timedelta
from companies.models import Company, Employee, Attendance, Schedule, Absence
import logging

logger = logging.getLogger(__name__)


def detect_late_arrivals():
    """
    Tâche quotidienne : Détecte les retards du jour
    À exécuter après 10h du matin
    """
    logger.info("🔍 Détection des retards du jour...")
    
    today = timezone.now().date()
    late_count = 0
    
    # Récupérer toutes les entreprises actives
    companies = Company.objects.filter(is_active=True)
    
    for company in companies:
        # Récupérer les employés actifs avec horaires
        employees = Employee.objects.filter(
            company=company,
            is_active=True,
            schedule__isnull=False
        ).select_related('schedule')
        
        for employee in employees:
            # Récupérer le premier pointage ENTRÉE du jour
            first_entry = Attendance.objects.filter(
                employee=employee,
                timestamp__date=today,
                attendance_type='ENTRÉE'
            ).order_by('timestamp').first()
            
            if first_entry and first_entry.status == 'NORMAL':
                # Calculer le retard
                arrival_time = first_entry.timestamp.time()
                expected_time = employee.schedule.work_start_time
                
                if arrival_time > expected_time:
                    # Calculer les minutes de retard
                    arrival_datetime = datetime.combine(today, arrival_time)
                    expected_datetime = datetime.combine(today, expected_time)
                    delay_minutes = (arrival_datetime - expected_datetime).seconds // 60
                    
                    # Marquer comme retard si > 5 minutes
                    if delay_minutes > 5:
                        first_entry.status = 'RETARD'
                        first_entry.save(update_fields=['status'])
                        late_count += 1
                        
                        logger.info(f"⏰ Retard détecté: {employee.full_name} ({delay_minutes} min)")
                        
                        # Envoyer notification si > 15 minutes
                        if delay_minutes > 15:
                            send_late_notification(employee, first_entry, delay_minutes)
    
    logger.info(f"✅ Détection terminée: {late_count} retards détectés")
    return late_count


def detect_absences():
    """
    Tâche quotidienne : Détecte les absences du jour
    À exécuter après 10h du matin
    """
    logger.info("🔍 Détection des absences du jour...")
    
    today = timezone.now().date()
    absence_count = 0
    
    # Récupérer toutes les entreprises actives
    companies = Company.objects.filter(is_active=True)
    
    for company in companies:
        # Récupérer les employés actifs avec horaires
        employees = Employee.objects.filter(
            company=company,
            is_active=True,
            schedule__isnull=False
        ).select_related('schedule')
        
        for employee in employees:
            # Vérifier si l'employé doit travailler aujourd'hui
            weekday = today.weekday()  # 0 = lundi, 6 = dimanche
            schedule = employee.schedule
            
            # Si pas d'horaire pour ce jour, ignorer
            should_work = False
            if weekday == 0 and schedule.monday:
                should_work = True
            elif weekday == 1 and schedule.tuesday:
                should_work = True
            elif weekday == 2 and schedule.wednesday:
                should_work = True
            elif weekday == 3 and schedule.thursday:
                should_work = True
            elif weekday == 4 and schedule.friday:
                should_work = True
            elif weekday == 5 and schedule.saturday:
                should_work = True
            elif weekday == 6 and schedule.sunday:
                should_work = True
            
            if not should_work:
                continue
            
            # Vérifier s'il y a un pointage ENTRÉE aujourd'hui
            has_entry = Attendance.objects.filter(
                employee=employee,
                timestamp__date=today,
                attendance_type='ENTRÉE'
            ).exists()
            
            if not has_entry:
                # Vérifier si absence déjà enregistrée
                absence_exists = Absence.objects.filter(
                    employee=employee,
                    date=today
                ).exists()
                
                if not absence_exists:
                    # Créer une absence
                    absence = Absence.objects.create(
                        employee=employee,
                        date=today,
                        status='ABSENT',
                        notified=False
                    )
                    absence_count += 1
                    
                    logger.info(f"❌ Absence détectée: {employee.full_name}")
                    
                    # Envoyer notification
                    send_absence_notification(employee, absence)
    
    logger.info(f"✅ Détection terminée: {absence_count} absences détectées")
    return absence_count


def send_late_notification(employee, attendance, delay_minutes):
    """
    Envoie une notification email pour un retard
    """
    try:
        company = employee.company
        owner = company.owner
        
        subject = f"⏰ Retard détecté - {employee.full_name}"
        
        # Calculer les temps
        arrival_time = attendance.timestamp
        expected_time = datetime.combine(attendance.timestamp.date(), employee.schedule.work_start_time)
        dashboard_url = f"{settings.SITE_URL}/dashboard/"
        
        context = {
            'employee': employee,
            'attendance': attendance,
            'delay_minutes': delay_minutes,
            'company': company,
            'arrival_time': arrival_time,
            'expected_time': expected_time,
            'dashboard_url': dashboard_url,
        }
        
        html_message = render_to_string('emails/late_notification.html', context)
        
        text_message = f"""
Bonjour,

Un retard a été détecté pour l'employé {employee.full_name}.

Détails:
- Employé: {employee.full_name} ({employee.employee_id})
- Date: {attendance.timestamp.strftime('%d/%m/%Y')}
- Heure d'arrivée: {attendance.timestamp.strftime('%H:%M')}
- Retard: {delay_minutes} minutes
- Horaire prévu: {employee.schedule.work_start_time.strftime('%H:%M')}

Vous pouvez consulter le détail dans le dashboard.

Cordialement,
VisionTrack
        """
        
        send_mail(
            subject=subject,
            message=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[owner.email],
            html_message=html_message,
            fail_silently=True,
        )
        
        logger.info(f"📧 Notification retard envoyée pour {employee.full_name}")
        
    except Exception as e:
        logger.error(f"❌ Erreur envoi notification retard: {e}")


def send_absence_notification(employee, absence):
    """
    Envoie une notification email pour une absence
    """
    try:
        company = employee.company
        owner = company.owner
        
        subject = f"❌ Absence détectée - {employee.full_name}"
        
        dashboard_url = f"{settings.SITE_URL}/dashboard/"
        
        context = {
            'employee': employee,
            'absence': absence,
            'company': company,
            'date': absence.date,
            'dashboard_url': dashboard_url,
        }
        
        html_message = render_to_string('emails/absence_notification.html', context)
        
        text_message = f"""
Bonjour,

Une absence a été détectée pour l'employé {employee.full_name}.

Détails:
- Employé: {employee.full_name} ({employee.employee_id})
- Date: {absence.date.strftime('%d/%m/%Y')}
- Statut: Absence non justifiée
- Horaire prévu: {employee.schedule.work_start_time.strftime('%H:%M')}

Aucun pointage n'a été enregistré pour cet employé aujourd'hui.

Vous pouvez consulter le détail dans le dashboard.

Cordialement,
VisionTrack
        """
        
        send_mail(
            subject=subject,
            message=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[owner.email],
            html_message=html_message,
            fail_silently=True,
        )
        
        # Marquer comme notifié
        absence.notified = True
        absence.notified_at = timezone.now()
        absence.save(update_fields=['notified', 'notified_at'])
        
        logger.info(f"📧 Notification absence envoyée pour {employee.full_name}")
        
    except Exception as e:
        logger.error(f"❌ Erreur envoi notification absence: {e}")


def schedule_daily_tasks():
    """
    Programme les tâches quotidiennes
    À appeler au démarrage de l'application
    """
    from django_q.tasks import schedule
    from django_q.models import Schedule as QSchedule
    
    # Supprimer les anciens schedules
    QSchedule.objects.filter(name__startswith='visiontrack_').delete()
    
    # Détecter les retards tous les jours à 10h00
    schedule(
        'dashboard.tasks.detect_late_arrivals',
        name='visiontrack_detect_late',
        schedule_type='D',  # Daily
        next_run=timezone.now().replace(hour=10, minute=0, second=0),
    )
    
    # Détecter les absences tous les jours à 10h15
    schedule(
        'dashboard.tasks.detect_absences',
        name='visiontrack_detect_absences',
        schedule_type='D',  # Daily
        next_run=timezone.now().replace(hour=10, minute=15, second=0),
    )
    
    logger.info("✅ Tâches quotidiennes programmées")
