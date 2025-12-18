# Fichier de tests pour VisionTrack
from django.test import TestCase
from core.models import Employee, Schedule, Attendance
from core.services import FaceEmbeddingService, AttendanceService
from django.utils import timezone
from datetime import time


class EmployeeModelTest(TestCase):
    """Tests pour le modèle Employee"""
    
    def setUp(self):
        self.employee = Employee.objects.create(
            employee_id="TEST001",
            first_name="Jean",
            last_name="Test",
            email="jean.test@example.com"
        )
    
    def test_employee_creation(self):
        """Vérifier la création d'un employé"""
        self.assertEqual(self.employee.employee_id, "TEST001")
        self.assertEqual(self.employee.full_name, "Jean Test")
    
    def test_employee_embedding(self):
        """Vérifier le stockage des embeddings"""
        test_embedding = [0.1, 0.2, 0.3, 0.4, 0.5]
        self.employee.set_embedding_vector(test_embedding)
        self.employee.save()
        
        retrieved_embedding = self.employee.get_embedding_vector()
        self.assertEqual(retrieved_embedding, test_embedding)


class ScheduleModelTest(TestCase):
    """Tests pour le modèle Schedule"""
    
    def setUp(self):
        self.employee = Employee.objects.create(
            employee_id="TEST001",
            first_name="Jean",
            last_name="Test",
            email="jean.test@example.com"
        )
        
        self.schedule = Schedule.objects.create(
            employee=self.employee,
            day_of_week=0,  # Lundi
            start_time=time(9, 0),
            end_time=time(17, 0),
            tolerance_minutes=15
        )
    
    def test_schedule_creation(self):
        """Vérifier la création d'un horaire"""
        self.assertEqual(self.schedule.employee, self.employee)
        self.assertEqual(self.schedule.day_of_week, 0)
    
    def test_is_on_time(self):
        """Vérifier la détection des retards"""
        # À l'heure
        self.assertEqual(self.schedule.is_on_time(time(9, 0)), 'AVANCE')
        
        # Léger retard dans la tolérance
        self.assertEqual(self.schedule.is_on_time(time(9, 10)), 'À L\'HEURE')
        
        # Retard
        self.assertEqual(self.schedule.is_on_time(time(9, 20)), 'RETARD')


class AttendanceModelTest(TestCase):
    """Tests pour le modèle Attendance"""
    
    def setUp(self):
        self.employee = Employee.objects.create(
            employee_id="TEST001",
            first_name="Jean",
            last_name="Test",
            email="jean.test@example.com"
        )
    
    def test_attendance_creation(self):
        """Vérifier la création d'un pointage"""
        attendance = Attendance.objects.create(
            employee=self.employee,
            attendance_type='ENTRÉE',
            status='À L\'HEURE'
        )
        
        self.assertEqual(attendance.employee, self.employee)
        self.assertEqual(attendance.attendance_type, 'ENTRÉE')
    
    def test_cooldown(self):
        """Vérifier le système de cooldown"""
        # Premier pointage
        Attendance.objects.create(
            employee=self.employee,
            attendance_type='ENTRÉE',
            status='À L\'HEURE'
        )
        
        # Devrait être bloqué par le cooldown
        can_register = Attendance.can_register_attendance(
            self.employee,
            'ENTRÉE',
            cooldown_minutes=5
        )
        
        self.assertFalse(can_register)


class FaceEmbeddingServiceTest(TestCase):
    """Tests pour le service d'embeddings"""
    
    def setUp(self):
        self.service = FaceEmbeddingService()
    
    def test_calculate_distance(self):
        """Vérifier le calcul de distance entre embeddings"""
        emb1 = [1.0, 0.0, 0.0]
        emb2 = [1.0, 0.0, 0.0]
        
        # Distance entre vecteurs identiques devrait être 0
        distance = self.service.calculate_distance(emb1, emb2)
        self.assertAlmostEqual(distance, 0.0, places=5)
    
    def test_distance_different_vectors(self):
        """Vérifier la distance entre vecteurs différents"""
        emb1 = [1.0, 0.0, 0.0]
        emb2 = [0.0, 1.0, 0.0]
        
        distance = self.service.calculate_distance(emb1, emb2)
        self.assertGreater(distance, 0.0)


class AttendanceServiceTest(TestCase):
    """Tests pour le service de pointage"""
    
    def setUp(self):
        self.employee = Employee.objects.create(
            employee_id="TEST001",
            first_name="Jean",
            last_name="Test",
            email="jean.test@example.com"
        )
    
    def test_register_attendance(self):
        """Vérifier l'enregistrement d'un pointage"""
        attendance = AttendanceService.register_attendance(
            employee=self.employee,
            attendance_type='ENTRÉE',
            confidence=0.95
        )
        
        self.assertIsNotNone(attendance)
        self.assertEqual(attendance.employee, self.employee)
        self.assertEqual(attendance.confidence, 0.95)
    
    def test_get_today_statistics(self):
        """Vérifier la récupération des statistiques"""
        # Créer quelques pointages
        for i in range(3):
            Attendance.objects.create(
                employee=self.employee,
                attendance_type='ENTRÉE',
                status='À L\'HEURE'
            )
        
        stats = AttendanceService.get_today_statistics()
        
        self.assertEqual(stats['entries'], 3)
        self.assertEqual(stats['on_time'], 3)
