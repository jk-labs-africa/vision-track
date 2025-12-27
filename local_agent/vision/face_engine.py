"""
Moteur de reconnaissance faciale pour l'agent local
"""
import cv2
import numpy as np
from deepface import DeepFace
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict

logger = logging.getLogger(__name__)


class FaceRecognitionEngine:
    """
    Moteur de détection et reconnaissance faciale
    """
    
    def __init__(self, config: dict):
        """
        Args:
            config: {
                'confidence_threshold': 0.75,
                'model_name': 'Facenet',
                'detector_backend': 'opencv',
                'frame_skip': 3,
                'cooldown_minutes': 5
            }
        """
        self.config = config
        self.confidence_threshold = config.get('confidence_threshold', 0.75)
        self.model_name = config.get('model_name', 'Facenet')
        self.detector_backend = config.get('detector_backend', 'opencv')
        self.frame_skip = config.get('frame_skip', 3)
        self.cooldown_minutes = config.get('cooldown_minutes', 5)
        
        # Détecteur de visages Haar Cascade (rapide et fiable)
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        
        # Base de données des embeddings (chargée depuis le cloud)
        self.embeddings_db = {}  # {employee_id: embedding_vector}
        self.employee_names = {}  # {employee_id: full_name}
        
        # Anti-double pointage (cooldown)
        self.last_detection = defaultdict(lambda: None)
        
        # Compteur de frames
        self.frame_count = 0
        
        logger.info(f"✅ Moteur de reconnaissance initialisé ({self.model_name})")
    
    def load_embeddings(self, employees_data: List[Dict]):
        """
        Charge les embeddings des employés depuis le cloud
        
        Args:
            employees_data: Liste de dicts {
                'employee_id': str,
                'full_name': str,
                'face_embedding': List[float]
            }
        """
        self.embeddings_db.clear()
        self.employee_names.clear()
        
        for emp in employees_data:
            employee_id = emp.get('employee_id')
            embedding = emp.get('face_embedding')
            full_name = emp.get('full_name')
            
            if employee_id and embedding and full_name:
                self.embeddings_db[employee_id] = np.array(embedding)
                self.employee_names[employee_id] = full_name
        
        logger.info(f"✅ {len(self.embeddings_db)} employés chargés en mémoire")
    
    def detect_faces(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Détecte les visages dans une frame
        
        Args:
            frame: Image BGR de OpenCV
        
        Returns:
            Liste de tuples (x, y, w, h) pour chaque visage
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(50, 50)
        )
        
        return faces
    
    def extract_embedding(self, face_img: np.ndarray) -> Optional[np.ndarray]:
        """
        Extrait l'embedding d'une région faciale
        
        Args:
            face_img: Image du visage (BGR)
        
        Returns:
            Vecteur embedding ou None
        """
        try:
            # DeepFace.represent retourne une liste avec un dict
            embedding_objs = DeepFace.represent(
                img_path=face_img,
                model_name=self.model_name,
                detector_backend=self.detector_backend,
                enforce_detection=False
            )
            
            if embedding_objs and len(embedding_objs) > 0:
                embedding = embedding_objs[0].get('embedding')
                return np.array(embedding)
        
        except Exception as e:
            logger.warning(f"Erreur extraction embedding: {e}")
        
        return None
    
    def compare_embeddings(self, embedding: np.ndarray) -> Optional[Tuple[str, float]]:
        """
        Compare un embedding avec la base de données
        
        Args:
            embedding: Vecteur du visage détecté
        
        Returns:
            (employee_id, distance) ou None
        """
        if len(self.embeddings_db) == 0:
            return None
        
        best_match = None
        min_distance = float('inf')
        
        # Normaliser l'embedding pour comparaison cohérente
        embedding_norm = embedding / np.linalg.norm(embedding)
        
        for employee_id, db_embedding in self.embeddings_db.items():
            # Normaliser l'embedding de la base
            db_embedding_norm = db_embedding / np.linalg.norm(db_embedding)
            
            # Distance euclidienne sur vecteurs normalisés
            distance = np.linalg.norm(embedding_norm - db_embedding_norm)
            
            if distance < min_distance:
                min_distance = distance
                best_match = employee_id
        
        # Avec normalisation, seuil typique: ~0.6-0.8
        # Convertir en confiance (0 = différent, 1 = identique)
        confidence = 1.0 - min(min_distance / 2.0, 1.0)
        
        logger.info(f"📊 Distance minimale: {min_distance:.3f} | Confiance: {confidence:.3f} | Seuil: {self.confidence_threshold}")
        
        if confidence >= self.confidence_threshold:
            return (best_match, confidence)
        
        return None
    
    def can_register(self, employee_id: str) -> bool:
        """
        Vérifie si l'employé peut être pointé (cooldown)
        
        Args:
            employee_id: ID de l'employé
        
        Returns:
            True si le pointage est autorisé
        """
        last_time = self.last_detection.get(employee_id)
        
        if last_time is None:
            return True
        
        elapsed = datetime.now() - last_time
        return elapsed >= timedelta(minutes=self.cooldown_minutes)
    
    def register_detection(self, employee_id: str):
        """
        Enregistre l'heure de détection (pour cooldown)
        
        Args:
            employee_id: ID de l'employé
        """
        self.last_detection[employee_id] = datetime.now()
    
    def process_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, List[Dict]]:
        """
        Traite une frame: détection + reconnaissance
        
        Args:
            frame: Image BGR de OpenCV
        
        Returns:
            (frame_annotée, liste_détections)
            
        liste_détections: [{
            'employee_id': str,
            'full_name': str,
            'confidence': float,
            'bbox': (x, y, w, h),
            'can_register': bool
        }]
        """
        detections = []
        
        # Détection des visages
        faces = self.detect_faces(frame)
        
        if len(faces) > 0:
            logger.info(f"🔍 {len(faces)} visage(s) détecté(s)")
        
        # Ne traiter qu'une frame sur N pour économiser CPU
        should_process = (self.frame_count % self.frame_skip == 0)
        self.frame_count += 1
        
        for (x, y, w, h) in faces:
            # Extraire la région faciale avec marge
            margin = 20
            y1 = max(0, y - margin)
            y2 = min(frame.shape[0], y + h + margin)
            x1 = max(0, x - margin)
            x2 = min(frame.shape[1], x + w + margin)
            
            face_img = frame[y1:y2, x1:x2]
            
            # Dessiner le rectangle
            color = (0, 165, 255)  # Orange par défaut
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            
            if should_process and face_img.size > 0:
                # Extraire l'embedding
                embedding = self.extract_embedding(face_img)
                
                if embedding is not None:
                    logger.info(f"✅ Embedding extrait (dimension: {len(embedding)})")
                    # Comparer avec la BDD
                    match = self.compare_embeddings(embedding)
                    
                    if match:
                        logger.info(f"✅ Match trouvé !")
                    else:
                        logger.warning("❌ Aucun match trouvé (confiance insuffisante)")
                    
                    if match:
                        employee_id, confidence = match
                        full_name = self.employee_names.get(employee_id, 'Inconnu')
                        can_register = self.can_register(employee_id)
                        
                        detections.append({
                            'employee_id': employee_id,
                            'full_name': full_name,
                            'confidence': confidence,
                            'bbox': (x, y, w, h),
                            'can_register': can_register
                        })
                        
                        # Dessiner en vert si identifié
                        color = (0, 255, 0) if can_register else (0, 165, 255)
                        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                        
                        # Texte avec nom et confiance
                        text = f"{full_name} ({confidence:.2f})"
                        cv2.putText(
                            frame,
                            text,
                            (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.6,
                            color,
                            2
                        )
                        
                        # Badge cooldown
                        if not can_register:
                            cv2.putText(
                                frame,
                                "COOLDOWN",
                                (x, y + h + 20),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.5,
                                (0, 165, 255),
                                1
                            )
        
        return frame, detections
    
    def get_stats(self) -> dict:
        """
        Retourne les statistiques du moteur
        
        Returns:
            Dict avec stats
        """
        return {
            'employees_loaded': len(self.embeddings_db),
            'frames_processed': self.frame_count,
            'cooldown_active': len([k for k, v in self.last_detection.items() if v is not None]),
            'confidence_threshold': self.confidence_threshold,
            'model': self.model_name
        }
