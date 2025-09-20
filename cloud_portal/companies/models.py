import uuid
import logging
from datetime import timedelta

import cv2
import numpy as np
from deepface import DeepFace
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from django.utils.crypto import get_random_string

logger = logging.getLogger(__name__)


class Company(models.Model):
    SUBSCRIPTION_CHOICES = [
        ("FREE", "Gratuit - 10 employés"),
        ("PREMIUM", "Premium - 100 employés"),
        ("ENTERPRISE", "Entreprise - Illimité"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name="Nom de l'entreprise")
    api_key = models.CharField(max_length=64, unique=True, editable=False)
    subscription_status = models.CharField(
        max_length=20,
        choices=SUBSCRIPTION_CHOICES,
        default="FREE",
    )
    max_employees = models.IntegerField(default=10)
    is_active = models.BooleanField(default=True)
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="companies",
        verbose_name="Propriétaire",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Entreprise"
        verbose_name_plural = "Entreprises"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.api_key:
            self.api_key = self._generate_api_key()
        super().save(*args, **kwargs)

    @staticmethod
    def _generate_api_key() -> str:
        return f"VT_{get_random_string(56)}"

    def regenerate_api_key(self) -> str:
        self.api_key = self._generate_api_key()
        self.save(update_fields=["api_key"])
        return self.api_key

    @property
    def employee_count(self) -> int:
        return self.employees.filter(is_active=True).count()

    @property
    def can_add_employee(self) -> bool:
        return self.employee_count < self.max_employees


class Schedule(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="schedules"
    )
    name = models.CharField(max_length=100, verbose_name="Nom de l'horaire")
    start_time = models.TimeField(verbose_name="Heure de début")
    end_time = models.TimeField(verbose_name="Heure de fin")

    # Working days
    monday = models.BooleanField(default=True)
    tuesday = models.BooleanField(default=True)
    wednesday = models.BooleanField(default=True)
    thursday = models.BooleanField(default=True)
    friday = models.BooleanField(default=True)
    saturday = models.BooleanField(default=False)
    sunday = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Emploi du temps"
        verbose_name_plural = "Emplois du temps"
        ordering = ["name"]
        unique_together = ["company", "name"]

    def __str__(self):
        return f"{self.name} ({self.start_time} - {self.end_time})"


class Employee(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="employees"
    )
    schedule = models.ForeignKey(
        Schedule,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees",
    )

    employee_id = models.CharField(max_length=50, verbose_name="Matricule")
    full_name = models.CharField(max_length=200, verbose_name="Nom complet")
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)

    photo = models.ImageField(upload_to="employees/photos/")
    face_embedding = models.JSONField(null=True, blank=True)
    embedding_generated_at = models.DateTimeField(null=True, blank=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Employé"
        verbose_name_plural = "Employés"
        unique_together = [["company", "employee_id"]]
        ordering = ["full_name"]
        indexes = [
            models.Index(fields=["company", "is_active"]),
            models.Index(fields=["employee_id"]),
        ]

    def __str__(self):
        return f"{self.full_name} ({self.employee_id})"

    @property
    def has_valid_embedding(self) -> bool:
        return (
            isinstance(self.face_embedding, list)
            and len(self.face_embedding) == 128
        )

    @property
    def photo_url(self):
        return self.photo.url if self.photo else None

    def generate_embedding(self) -> bool:
        if not self.photo:
            raise ValueError("No photo available for this employee.")

        result = DeepFace.represent(
            self.photo.path,
            model_name="Facenet",
            detector_backend="opencv",
            enforce_detection=True,
        )
        self.face_embedding = result[0]["embedding"]
        self.embedding_generated_at = timezone.now()
        self.save(update_fields=["face_embedding", "embedding_generated_at"])
        return True


class Attendance(models.Model):
    TYPE_CHOICES = [("ENTREE", "Entrée"), ("SORTIE", "Sortie")]
    STATUS_CHOICES = [
        ("NORMAL", "Normal"),
        ("RETARD", "Retard"),
        ("AVANCE", "Avance"),
    ]
    SOURCE_CHOICES = [
        ("LOCAL_AGENT", "Agent Local"),
        ("WEB", "Interface Web"),
        ("MOBILE", "Application Mobile"),
        ("API", "API Externe"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="attendances"
    )
    timestamp = models.DateTimeField()
    attendance_type = models.CharField(
        max_length=10, choices=TYPE_CHOICES, default="ENTREE"
    )
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default="NORMAL"
    )
    confidence = models.FloatField(default=0.0)
    source = models.CharField(
        max_length=20, choices=SOURCE_CHOICES, default="LOCAL_AGENT"
    )
    # Used for deduplication when syncing offline records
    offline_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Pointage"
        verbose_name_plural = "Pointages"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["employee", "-timestamp"]),
            models.Index(fields=["timestamp"]),
            models.Index(fields=["offline_id"]),
        ]

    def __str__(self):
        return f"{self.employee.full_name} — {self.attendance_type} ({self.timestamp})"

    @property
    def company(self):
        return self.employee.company

    @staticmethod
    def get_next_type(employee, current_timestamp=None) -> str:
        """Return the expected next attendance type for an employee.

        Alternates ENTREE/SORTIE based on the last record.
        Resets to ENTREE if more than 12 hours have elapsed.
        """
        if current_timestamp is None:
            current_timestamp = timezone.now()

        last = (
            Attendance.objects.filter(employee=employee)
            .order_by("-timestamp")
            .first()
        )

        if not last:
            return "ENTREE"

        if current_timestamp - last.timestamp > timedelta(hours=12):
            return "ENTREE"

        return "SORTIE" if last.attendance_type == "ENTREE" else "ENTREE"


class AttendanceReport(models.Model):
    REPORT_TYPE_CHOICES = [
        ("DAILY", "Journalier"),
        ("WEEKLY", "Hebdomadaire"),
        ("MONTHLY", "Mensuel"),
        ("CUSTOM", "Personnalisé"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="reports"
    )
    start_date = models.DateField()
    end_date = models.DateField()
    report_file = models.FileField(upload_to="reports/", null=True, blank=True)
    report_type = models.CharField(
        max_length=20, choices=REPORT_TYPE_CHOICES, default="DAILY"
    )
    total_attendances = models.IntegerField(default=0)
    total_late = models.IntegerField(default=0)
    total_early = models.IntegerField(default=0)
    generated_at = models.DateTimeField(auto_now_add=True)
    generated_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        verbose_name = "Rapport"
        verbose_name_plural = "Rapports"
        ordering = ["-generated_at"]

    def __str__(self):
        return f"Rapport {self.report_type} — {self.company.name} ({self.start_date})"


class AgentDevice(models.Model):
    CAMERA_CHOICES = [("WEBCAM", "Webcam"), ("IP", "Caméra IP")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="agents"
    )
    device_name = models.CharField(max_length=200)
    device_id = models.CharField(max_length=100, unique=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    camera_type = models.CharField(
        max_length=20, choices=CAMERA_CHOICES, default="WEBCAM"
    )
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Agent Local"
        verbose_name_plural = "Agents Locaux"
        ordering = ["-last_seen"]

    def __str__(self):
        return f"{self.device_name} ({self.company.name})"


class Absence(models.Model):
    STATUS_CHOICES = [
        ("ABSENT", "Absent non justifié"),
        ("JUSTIFIED", "Absence justifiée"),
        ("SICK", "Maladie"),
        ("VACATION", "Congé"),
        ("OTHER", "Autre"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="absences"
    )
    date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="ABSENT")
    justification = models.TextField(blank=True, null=True)
    justification_file = models.FileField(
        upload_to="absences/", blank=True, null=True
    )
    notified = models.BooleanField(default=False)
    notified_at = models.DateTimeField(null=True, blank=True)
    detected_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Absence"
        verbose_name_plural = "Absences"
        ordering = ["-date"]
        unique_together = ["employee", "date"]

    def __str__(self):
        return f"{self.employee.full_name} — {self.date} ({self.get_status_display()})"

    @property
    def company(self):
        return self.employee.company
