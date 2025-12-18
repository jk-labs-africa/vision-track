"""
Modèles Django pour VisionTrack
"""
from django.db import models
from django.core.validators import FileExtensionValidator
from django.utils import timezone
from datetime import timedelta
import json


class Employee(models.Model):
    """
    Modèle représentant un employé avec ses informations biométriques
    """
    employee_id = models.CharField(
        max_length=50, 
        unique=True, 
        verbose_name="Identifiant Employé"
    )
    first_name = models.CharField(max_length=100, verbose_name="Prénom")
    last_name = models.CharField(max_length=100, verbose_name="Nom")
    email = models.EmailField(unique=True, verbose_name="Email")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")
    
    photo_reference = models.ImageField(
        upload_to='references/',
        validators=[FileExtensionValidator(['jpg', 'jpeg', 'png'])],
        verbose_name="Photo de référence"
    )
    
    # Stockage de l'embedding facial (vecteur)
    face_embedding = models.JSONField(
        null=True, 
        blank=True,
        verbose_name="Embedding facial",
        help_text="Vecteur d'embedding généré par DeepFace"
    )
    
    is_active = models.BooleanField(default=True, verbose_name="Actif")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Dernière mise à jour")
    
    class Meta:
        verbose_name = "Employé"
        verbose_name_plural = "Employés"
        ordering = ['last_name', 'first_name']
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.employee_id})"
    
    @property
    def full_name(self):
        """Retourne le nom complet de l'employé"""
        return f"{self.first_name} {self.last_name}"
    
    def get_embedding_vector(self):
        """Retourne l'embedding sous forme de liste Python"""
        if self.face_embedding:
            if isinstance(self.face_embedding, str):
                return json.loads(self.face_embedding)
            return self.face_embedding
        return None
    
    def set_embedding_vector(self, embedding_list):
        """Définit l'embedding à partir d'une liste/array"""
        if hasattr(embedding_list, 'tolist'):
            # Convertir numpy array en liste
            embedding_list = embedding_list.tolist()
        self.face_embedding = embedding_list


class Schedule(models.Model):
    """
    Modèle représentant l'emploi du temps d'un employé
    """
    DAYS_OF_WEEK = [
        (0, 'Lundi'),
        (1, 'Mardi'),
        (2, 'Mercredi'),
        (3, 'Jeudi'),
        (4, 'Vendredi'),
        (5, 'Samedi'),
        (6, 'Dimanche'),
    ]
    
    employee = models.ForeignKey(
        Employee, 
        on_delete=models.CASCADE, 
        related_name='schedules',
        verbose_name="Employé"
    )
    day_of_week = models.IntegerField(
        choices=DAYS_OF_WEEK,
        verbose_name="Jour de la semaine"
    )
    start_time = models.TimeField(verbose_name="Heure de début")
    end_time = models.TimeField(verbose_name="Heure de fin")
    
    # Tolérance en minutes pour les retards
    tolerance_minutes = models.IntegerField(
        default=15,
        verbose_name="Tolérance (minutes)",
        help_text="Nombre de minutes de retard tolérées"
    )
    
    is_active = models.BooleanField(default=True, verbose_name="Actif")
    
    class Meta:
        verbose_name = "Emploi du temps"
        verbose_name_plural = "Emplois du temps"
        ordering = ['day_of_week', 'start_time']
        unique_together = ['employee', 'day_of_week', 'start_time']
    
    def __str__(self):
        day_name = dict(self.DAYS_OF_WEEK)[self.day_of_week]
        return f"{self.employee.full_name} - {day_name} ({self.start_time}-{self.end_time})"
    
    def is_on_time(self, arrival_time):
        """
        Vérifie si l'heure d'arrivée est dans les temps
        """
        # Convertir en minutes depuis minuit pour faciliter la comparaison
        scheduled_minutes = self.start_time.hour * 60 + self.start_time.minute
        arrival_minutes = arrival_time.hour * 60 + arrival_time.minute
        
        difference = arrival_minutes - scheduled_minutes
        
        if difference <= 0:
            return 'AVANCE'
        elif difference <= self.tolerance_minutes:
            return 'À L\'HEURE'
        else:
            return 'RETARD'


class Attendance(models.Model):
    """
    Modèle représentant un enregistrement de pointage
    """
    TYPE_CHOICES = [
        ('ENTRÉE', 'Entrée'),
        ('SORTIE', 'Sortie'),
    ]
    
    STATUS_CHOICES = [
        ('À L\'HEURE', 'À l\'heure'),
        ('RETARD', 'Retard'),
        ('AVANCE', 'Avance'),
        ('HORS HORAIRE', 'Hors horaire'),
    ]
    
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='attendances',
        verbose_name="Employé"
    )
    timestamp = models.DateTimeField(
        default=timezone.now,
        verbose_name="Date et heure"
    )
    attendance_type = models.CharField(
        max_length=10,
        choices=TYPE_CHOICES,
        verbose_name="Type"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        verbose_name="Statut"
    )
    
    # Champ optionnel pour stocker la photo capturée lors du pointage
    captured_image = models.ImageField(
        upload_to='captures/%Y/%m/%d/',
        null=True,
        blank=True,
        verbose_name="Image capturée"
    )
    
    # Confiance de la reconnaissance (0-1)
    confidence = models.FloatField(
        null=True,
        blank=True,
        verbose_name="Confiance de reconnaissance"
    )
    
    notes = models.TextField(blank=True, verbose_name="Notes")
    
    class Meta:
        verbose_name = "Pointage"
        verbose_name_plural = "Pointages"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp']),
            models.Index(fields=['employee', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.employee.full_name} - {self.attendance_type} - {self.timestamp.strftime('%d/%m/%Y %H:%M')}"
    
    @classmethod
    def can_register_attendance(cls, employee, attendance_type, cooldown_minutes=5):
        """
        Vérifie si un employé peut pointer (système de cooldown)
        """
        last_attendance = cls.objects.filter(
            employee=employee,
            attendance_type=attendance_type
        ).order_by('-timestamp').first()
        
        if not last_attendance:
            return True
        
        time_since_last = timezone.now() - last_attendance.timestamp
        return time_since_last >= timedelta(minutes=cooldown_minutes)
    
    def get_delay_minutes(self):
        """
        Calcule le nombre de minutes de retard/avance
        """
        # Récupérer l'horaire prévu pour ce jour
        day_of_week = self.timestamp.weekday()
        schedule = Schedule.objects.filter(
            employee=self.employee,
            day_of_week=day_of_week,
            is_active=True
        ).first()
        
        if not schedule:
            return None
        
        scheduled_minutes = schedule.start_time.hour * 60 + schedule.start_time.minute
        actual_minutes = self.timestamp.hour * 60 + self.timestamp.minute
        
        return actual_minutes - scheduled_minutes


class AttendanceReport(models.Model):
    """
    Modèle pour stocker des rapports d'assiduité générés
    """
    title = models.CharField(max_length=200, verbose_name="Titre")
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='reports',
        verbose_name="Employé"
    )
    start_date = models.DateField(verbose_name="Date de début")
    end_date = models.DateField(verbose_name="Date de fin")
    
    total_days_worked = models.IntegerField(default=0, verbose_name="Jours travaillés")
    total_late = models.IntegerField(default=0, verbose_name="Nombre de retards")
    total_early = models.IntegerField(default=0, verbose_name="Nombre d'avances")
    
    report_data = models.JSONField(
        null=True,
        blank=True,
        verbose_name="Données du rapport"
    )
    
    generated_at = models.DateTimeField(auto_now_add=True, verbose_name="Généré le")
    generated_by = models.CharField(max_length=100, blank=True, verbose_name="Généré par")
    
    class Meta:
        verbose_name = "Rapport d'assiduité"
        verbose_name_plural = "Rapports d'assiduité"
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"{self.title} ({self.start_date} - {self.end_date})"
