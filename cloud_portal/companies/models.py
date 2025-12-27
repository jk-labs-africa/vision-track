"""
Modèles multi-tenant pour le portail Cloud
"""
from django.db import models
from django.contrib.auth.models import User
from django.utils.crypto import get_random_string
import uuid


class Company(models.Model):
    """
    Entreprise cliente (multi-tenant)
    """
    SUBSCRIPTION_CHOICES = [
        ('FREE', 'Gratuit - 10 employés'),
        ('PREMIUM', 'Premium - 100 employés'),
        ('ENTERPRISE', 'Entreprise - Illimité'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name="Nom de l'entreprise")
    api_key = models.CharField(max_length=64, unique=True, editable=False)
    subscription_status = models.CharField(
        max_length=20,
        choices=SUBSCRIPTION_CHOICES,
        default='FREE'
    )
    max_employees = models.IntegerField(default=10)
    is_active = models.BooleanField(default=True)
    
    # Relations
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='companies',
        verbose_name="Propriétaire"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Entreprise"
        verbose_name_plural = "Entreprises"
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.api_key:
            self.api_key = self.generate_api_key()
        super().save(*args, **kwargs)
    
    @staticmethod
    def generate_api_key():
        """Génère une clé API unique"""
        return f"VT_{get_random_string(56)}"
    
    def regenerate_api_key(self):
        """Régénère la clé API (sécurité)"""
        self.api_key = self.generate_api_key()
        self.save()
        return self.api_key
    
    @property
    def employee_count(self):
        """Nombre d'employés actifs"""
        return self.employees.filter(is_active=True).count()
    
    @property
    def can_add_employee(self):
        """Vérifie si la limite n'est pas atteinte"""
        return self.employee_count < self.max_employees


class Employee(models.Model):
    """
    Employé d'une entreprise
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='employees'
    )
    
    # Informations de base
    employee_id = models.CharField(max_length=50, verbose_name="Matricule")
    full_name = models.CharField(max_length=200, verbose_name="Nom complet")
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    
    # Photo et embedding
    photo = models.ImageField(
        upload_to='employees/photos/',
        verbose_name="Photo de référence"
    )
    face_embedding = models.JSONField(
        null=True,
        blank=True,
        verbose_name="Vecteur facial (128D)"
    )
    embedding_generated_at = models.DateTimeField(null=True, blank=True)
    
    # Emploi du temps
    schedule = models.ForeignKey(
        'Schedule',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees',
        verbose_name="Emploi du temps"
    )
    
    # Statut
    is_active = models.BooleanField(default=True, verbose_name="Actif")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Employé"
        verbose_name_plural = "Employés"
        unique_together = [['company', 'employee_id']]
        ordering = ['full_name']
        indexes = [
            models.Index(fields=['company', 'is_active']),
            models.Index(fields=['employee_id']),
        ]
    
    def __str__(self):
        return f"{self.full_name} ({self.employee_id})"
    
    @property
    def has_valid_embedding(self):
        """Vérifie si l'embedding est valide"""
        return (
            self.face_embedding is not None and
            isinstance(self.face_embedding, list) and
            len(self.face_embedding) == 128
        )
    
    @property
    def photo_url(self):
        """URL complète de la photo"""
        if self.photo:
            return self.photo.url
        return None
    
    def generate_embedding(self):
        """
        Génère l'embedding facial à partir de la photo
        """
        if not self.photo:
            raise ValueError("Aucune photo disponible")
        
        try:
            import cv2
            import numpy as np
            from deepface import DeepFace
            from django.utils import timezone
            
            # Lire l'image
            img_path = self.photo.path
            
            # Générer l'embedding avec DeepFace (détection automatique)
            result = DeepFace.represent(
                img_path,
                model_name="Facenet",
                detector_backend="opencv",
                enforce_detection=True
            )
            
            embedding = result[0]["embedding"]
            
            # Sauvegarder
            self.face_embedding = embedding
            self.embedding_generated_at = timezone.now()
            self.save(update_fields=['face_embedding', 'embedding_generated_at'])
            
            return True
            
        except Exception as e:
            raise ValueError(f"Erreur lors de la génération de l'embedding : {str(e)}")


class Attendance(models.Model):
    """
    Enregistrement de pointage
    """
    TYPE_CHOICES = [
        ('ENTRÉE', 'Entrée'),
        ('SORTIE', 'Sortie'),
    ]
    
    STATUS_CHOICES = [
        ('NORMAL', 'Normal'),
        ('RETARD', 'Retard'),
        ('AVANCE', 'Avance'),
    ]
    
    SOURCE_CHOICES = [
        ('LOCAL_AGENT', 'Agent Local'),
        ('WEB', 'Interface Web'),
        ('MOBILE', 'Application Mobile'),
        ('API', 'API Externe'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='attendances'
    )
    
    # Données du pointage
    timestamp = models.DateTimeField(verbose_name="Date et heure")
    attendance_type = models.CharField(
        max_length=10,
        choices=TYPE_CHOICES,
        default='ENTRÉE'
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='NORMAL'
    )
    
    # Métadonnées reconnaissance
    confidence = models.FloatField(
        default=0.0,
        verbose_name="Confiance de reconnaissance"
    )
    source = models.CharField(
        max_length=20,
        choices=SOURCE_CHOICES,
        default='LOCAL_AGENT'
    )
    
    # Synchronisation
    offline_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
        verbose_name="ID local (déduplication)"
    )
    synced_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Synchronisé le"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Pointage"
        verbose_name_plural = "Pointages"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['employee', '-timestamp']),
            models.Index(fields=['timestamp']),
            models.Index(fields=['offline_id']),
        ]
    
    def __str__(self):
        return f"{self.employee.full_name} - {self.attendance_type} ({self.timestamp})"
    
    @property
    def company(self):
        """Raccourci vers la company"""
        return self.employee.company
    
    @staticmethod
    def get_next_attendance_type(employee, current_timestamp=None):
        """
        Détermine automatiquement le type de pointage suivant (ENTRY/EXIT)
        basé sur le dernier pointage de l'employé.
        
        Args:
            employee: Instance Employee
            current_timestamp: datetime optionnel pour vérifier (défaut: maintenant)
        
        Returns:
            str: 'ENTRÉE' ou 'SORTIE'
        
        Logique:
        - Si aucun pointage aujourd'hui: ENTRÉE
        - Si dernier pointage = ENTRÉE: SORTIE
        - Si dernier pointage = SORTIE: ENTRÉE
        - Si dernier pointage > 12h: ENTRÉE (nouvelle journée)
        """
        from django.utils import timezone
        from datetime import timedelta
        
        if current_timestamp is None:
            current_timestamp = timezone.now()
        
        # Récupérer le dernier pointage
        last_attendance = Attendance.objects.filter(
            employee=employee
        ).order_by('-timestamp').first()
        
        # Pas de pointage précédent → ENTRÉE
        if not last_attendance:
            return 'ENTRÉE'
        
        # Vérifier si le dernier pointage est aujourd'hui
        time_since_last = current_timestamp - last_attendance.timestamp
        
        # Si > 12 heures depuis le dernier pointage → nouvelle journée → ENTRÉE
        if time_since_last > timedelta(hours=12):
            return 'ENTRÉE'
        
        # Alterner: ENTRÉE → SORTIE → ENTRÉE → SORTIE
        if last_attendance.attendance_type == 'ENTRÉE':
            return 'SORTIE'
        else:
            return 'ENTRÉE'
    
    @staticmethod
    def validate_attendance_sequence(employee, attendance_type, current_timestamp=None):
        """
        Vérifie si le type de pointage est cohérent avec la séquence
        
        Args:
            employee: Instance Employee
            attendance_type: 'ENTRÉE' ou 'SORTIE'
            current_timestamp: datetime optionnel
        
        Returns:
            dict: {
                'valid': bool,
                'expected_type': str,
                'warning': str or None
            }
        """
        expected_type = Attendance.get_next_attendance_type(employee, current_timestamp)
        
        if attendance_type == expected_type:
            return {
                'valid': True,
                'expected_type': expected_type,
                'warning': None
            }
        else:
            return {
                'valid': False,
                'expected_type': expected_type,
                'warning': f"Attendu: {expected_type}, Reçu: {attendance_type}"
            }


class AttendanceReport(models.Model):
    """
    Rapport de présence généré
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='reports'
    )
    
    # Période du rapport
    start_date = models.DateField(verbose_name="Date de début")
    end_date = models.DateField(verbose_name="Date de fin")
    
    # Fichier généré
    report_file = models.FileField(
        upload_to='reports/',
        null=True,
        blank=True
    )
    report_type = models.CharField(
        max_length=20,
        choices=[
            ('DAILY', 'Journalier'),
            ('WEEKLY', 'Hebdomadaire'),
            ('MONTHLY', 'Mensuel'),
            ('CUSTOM', 'Personnalisé'),
        ],
        default='DAILY'
    )
    
    # Statistiques
    total_attendances = models.IntegerField(default=0)
    total_late = models.IntegerField(default=0)
    total_early = models.IntegerField(default=0)
    
    # Timestamps
    generated_at = models.DateTimeField(auto_now_add=True)
    generated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    class Meta:
        verbose_name = "Rapport"
        verbose_name_plural = "Rapports"
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"Rapport {self.report_type} - {self.company.name} ({self.start_date})"


class AgentDevice(models.Model):
    """
    Appareil agent local enregistré
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='agents'
    )
    
    # Identification
    device_name = models.CharField(max_length=200, verbose_name="Nom de l'appareil")
    device_id = models.CharField(max_length=100, unique=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    # Statut
    is_active = models.BooleanField(default=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    
    # Configuration
    camera_type = models.CharField(
        max_length=20,
        choices=[('WEBCAM', 'Webcam'), ('IP', 'Caméra IP')],
        default='WEBCAM'
    )
    
    # Timestamps
    registered_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Agent Local"
        verbose_name_plural = "Agents Locaux"
        ordering = ['-last_seen']
    
    def __str__(self):
        return f"{self.device_name} ({self.company.name})"


class Absence(models.Model):
    """
    Gestion des absences détectées automatiquement
    """
    STATUS_CHOICES = [
        ('ABSENT', 'Absent non justifié'),
        ('JUSTIFIED', 'Absence justifiée'),
        ('SICK', 'Maladie'),
        ('VACATION', 'Congé'),
        ('OTHER', 'Autre'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='absences'
    )
    
    # Date et statut
    date = models.DateField(verbose_name="Date de l'absence")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ABSENT'
    )
    
    # Justification
    justification = models.TextField(
        blank=True,
        null=True,
        verbose_name="Justificatif"
    )
    justification_file = models.FileField(
        upload_to='absences/',
        blank=True,
        null=True,
        verbose_name="Document justificatif"
    )
    
    # Notification
    notified = models.BooleanField(default=False, verbose_name="Manager notifié")
    notified_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    detected_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Absence"
        verbose_name_plural = "Absences"
        ordering = ['-date']
        unique_together = ['employee', 'date']
    
    def __str__(self):
        return f"{self.employee.full_name} - {self.date} ({self.get_status_display()})"
    
    @property
    def company(self):
        """Raccourci vers la company"""
        return self.employee.company


class Schedule(models.Model):
    """
    Emploi du temps / Horaires de travail
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='schedules')
    
    name = models.CharField(max_length=100, verbose_name="Nom de l'horaire")
    start_time = models.TimeField(verbose_name="Heure de début")
    end_time = models.TimeField(verbose_name="Heure de fin")
    
    # Jours de la semaine
    monday = models.BooleanField(default=True, verbose_name="Lundi")
    tuesday = models.BooleanField(default=True, verbose_name="Mardi")
    wednesday = models.BooleanField(default=True, verbose_name="Mercredi")
    thursday = models.BooleanField(default=True, verbose_name="Jeudi")
    friday = models.BooleanField(default=True, verbose_name="Vendredi")
    saturday = models.BooleanField(default=False, verbose_name="Samedi")
    sunday = models.BooleanField(default=False, verbose_name="Dimanche")
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Emploi du temps"
        verbose_name_plural = "Emplois du temps"
        ordering = ['name']
        unique_together = ['company', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.start_time} - {self.end_time})"


# ==================== SIGNALS ====================
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

@receiver(pre_save, sender=Employee)
def detect_photo_change(sender, instance, **kwargs):
    """
    Détecte si la photo a changé pour forcer la régénération de l'embedding
    """
    if instance.pk:  # L'objet existe déjà
        try:
            old_instance = Employee.objects.get(pk=instance.pk)
            # Si la photo a changé, effacer l'embedding
            if old_instance.photo != instance.photo:
                instance.face_embedding = None
                instance.embedding_generated_at = None
        except Employee.DoesNotExist:
            pass

@receiver(post_save, sender=Employee)
def auto_generate_embedding(sender, instance, created, **kwargs):
    """
    Génère automatiquement l'embedding quand une photo est uploadée
    """
    # Éviter la récursion infinie
    if kwargs.get('raw', False):
        return
    
    # Si la photo existe mais pas d'embedding, générer
    if instance.photo and not instance.face_embedding:
        try:
            instance.generate_embedding()
            print(f"✅ Embedding auto-généré pour {instance.full_name}")
        except Exception as e:
            print(f"❌ Erreur génération embedding pour {instance.full_name}: {e}")
