"""
Services pour le calcul et la gestion des embeddings faciaux
"""
import numpy as np
from deepface import DeepFace
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class FaceEmbeddingService:
    """
    Service pour générer et comparer les embeddings faciaux
    """
    
    def __init__(self):
        self.model_name = settings.DEEPFACE_MODEL
        self.detector_backend = settings.DEEPFACE_DETECTOR
    
    def generate_embedding(self, image_path):
        """
        Génère l'embedding facial à partir d'une image
        
        Args:
            image_path: Chemin vers l'image
            
        Returns:
            numpy.array: Vecteur d'embedding ou None en cas d'erreur
        """
        try:
            logger.info(f"Génération de l'embedding pour: {image_path}")
            
            # Extraction de l'embedding avec DeepFace
            embedding_objs = DeepFace.represent(
                img_path=str(image_path),
                model_name=self.model_name,
                detector_backend=self.detector_backend,
                enforce_detection=True
            )
            
            if embedding_objs and len(embedding_objs) > 0:
                # Prendre le premier visage détecté
                embedding = embedding_objs[0]['embedding']
                logger.info(f"Embedding généré avec succès. Dimension: {len(embedding)}")
                return np.array(embedding)
            else:
                logger.warning("Aucun visage détecté dans l'image")
                return None
                
        except Exception as e:
            logger.error(f"Erreur lors de la génération de l'embedding: {str(e)}")
            return None
    
    def calculate_distance(self, embedding1, embedding2, metric='cosine'):
        """
        Calcule la distance entre deux embeddings
        
        Args:
            embedding1: Premier vecteur d'embedding
            embedding2: Second vecteur d'embedding
            metric: Métrique de distance ('cosine', 'euclidean', 'euclidean_l2')
            
        Returns:
            float: Distance entre les deux embeddings
        """
        try:
            # Convertir en numpy arrays si nécessaire
            emb1 = np.array(embedding1) if not isinstance(embedding1, np.ndarray) else embedding1
            emb2 = np.array(embedding2) if not isinstance(embedding2, np.ndarray) else embedding2
            
            if metric == 'cosine':
                # Distance cosinus: 1 - similarité cosinus
                return 1 - np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))
            
            elif metric == 'euclidean':
                # Distance euclidienne
                return np.linalg.norm(emb1 - emb2)
            
            elif metric == 'euclidean_l2':
                # Distance euclidienne normalisée
                return np.sqrt(np.sum((emb1 - emb2) ** 2))
            
            else:
                raise ValueError(f"Métrique non supportée: {metric}")
                
        except Exception as e:
            logger.error(f"Erreur lors du calcul de la distance: {str(e)}")
            return float('inf')
    
    def find_matching_employee(self, face_embedding, threshold=None):
        """
        Trouve l'employé correspondant à un embedding facial
        
        Args:
            face_embedding: Vecteur d'embedding du visage à identifier
            threshold: Seuil de distance maximale (utilise la config par défaut si None)
            
        Returns:
            tuple: (Employee, distance) ou (None, None) si aucune correspondance
        """
        from core.models import Employee
        
        if threshold is None:
            threshold = settings.FACE_RECOGNITION_THRESHOLD
        
        best_match = None
        best_distance = float('inf')
        
        # Récupérer tous les employés actifs avec un embedding
        employees = Employee.objects.filter(
            is_active=True,
            face_embedding__isnull=False
        )
        
        logger.info(f"Recherche parmi {employees.count()} employés")
        
        for employee in employees:
            stored_embedding = employee.get_embedding_vector()
            
            if stored_embedding is None:
                continue
            
            # Calculer la distance
            distance = self.calculate_distance(face_embedding, stored_embedding)
            logger.debug(f"Distance avec {employee.full_name}: {distance}")
            
            # Garder la meilleure correspondance
            if distance < best_distance:
                best_distance = distance
                best_match = employee
        
        # Vérifier si la meilleure correspondance est dans le seuil
        if best_match and best_distance <= threshold:
            logger.info(f"Correspondance trouvée: {best_match.full_name} (distance: {best_distance})")
            return best_match, best_distance
        else:
            logger.warning(f"Aucune correspondance trouvée (meilleure distance: {best_distance})")
            return None, None
    
    def verify_faces(self, img1_path, img2_path):
        """
        Vérifie si deux images représentent la même personne
        
        Args:
            img1_path: Chemin vers la première image
            img2_path: Chemin vers la seconde image
            
        Returns:
            dict: Résultat de la vérification avec la distance et le statut
        """
        try:
            result = DeepFace.verify(
                img1_path=str(img1_path),
                img2_path=str(img2_path),
                model_name=self.model_name,
                detector_backend=self.detector_backend,
                enforce_detection=True
            )
            return result
        except Exception as e:
            logger.error(f"Erreur lors de la vérification des visages: {str(e)}")
            return None


class AttendanceService:
    """
    Service pour la gestion des pointages
    """
    
    @staticmethod
    def register_attendance(employee, attendance_type, confidence=None, captured_image=None):
        """
        Enregistre un pointage pour un employé
        
        Args:
            employee: Instance de l'employé
            attendance_type: Type de pointage ('ENTRÉE' ou 'SORTIE')
            confidence: Niveau de confiance de la reconnaissance
            captured_image: Image capturée (optionnelle)
            
        Returns:
            Attendance: Instance du pointage créé ou None
        """
        from core.models import Attendance, Schedule
        from django.utils import timezone
        
        # Vérifier le cooldown
        cooldown_minutes = settings.COOLDOWN_MINUTES
        if not Attendance.can_register_attendance(employee, attendance_type, cooldown_minutes):
            logger.warning(f"Cooldown actif pour {employee.full_name}")
            return None
        
        # Déterminer le statut basé sur l'horaire
        now = timezone.now()
        day_of_week = now.weekday()
        
        schedule = Schedule.objects.filter(
            employee=employee,
            day_of_week=day_of_week,
            is_active=True
        ).first()
        
        if schedule and attendance_type == 'ENTRÉE':
            status = schedule.is_on_time(now.time())
        else:
            status = 'HORS HORAIRE' if not schedule else 'À L\'HEURE'
        
        # Créer le pointage
        attendance = Attendance.objects.create(
            employee=employee,
            attendance_type=attendance_type,
            status=status,
            confidence=confidence,
            captured_image=captured_image
        )
        
        logger.info(f"Pointage enregistré: {employee.full_name} - {attendance_type} - {status}")
        return attendance
    
    @staticmethod
    def get_today_statistics():
        """
        Récupère les statistiques du jour
        
        Returns:
            dict: Statistiques (présents, retards, etc.)
        """
        from core.models import Attendance
        from django.utils import timezone
        from django.db.models import Count, Q
        
        today = timezone.now().date()
        
        # Pointages du jour
        today_attendances = Attendance.objects.filter(
            timestamp__date=today
        )
        
        stats = {
            'total_attendances': today_attendances.count(),
            'entries': today_attendances.filter(attendance_type='ENTRÉE').count(),
            'exits': today_attendances.filter(attendance_type='SORTIE').count(),
            'late': today_attendances.filter(status='RETARD').count(),
            'on_time': today_attendances.filter(status='À L\'HEURE').count(),
            'early': today_attendances.filter(status='AVANCE').count(),
            'present_employees': today_attendances.filter(
                attendance_type='ENTRÉE'
            ).values('employee').distinct().count()
        }
        
        return stats
