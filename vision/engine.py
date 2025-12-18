"""
Moteur de reconnaissance faciale en temps réel avec OpenCV et DeepFace
"""
import cv2
import numpy as np
from deepface import DeepFace
from django.conf import settings
from datetime import datetime, timedelta
import threading
import logging
import time
from collections import defaultdict

logger = logging.getLogger(__name__)


class FaceRecognitionEngine:
    """
    Moteur principal de reconnaissance faciale en temps réel
    """
    
    def __init__(self):
        """Initialise le moteur de reconnaissance"""
        # Utilisation de Haar Cascade d'OpenCV (plus stable que cvzone/mediapipe)
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.model_name = settings.DEEPFACE_MODEL
        self.detector_backend = settings.DEEPFACE_DETECTOR
        self.threshold = settings.FACE_RECOGNITION_THRESHOLD
        self.frame_skip = settings.FRAME_SKIP
        self.cooldown_minutes = settings.COOLDOWN_MINUTES
        
        # Cache pour éviter les pointages multiples
        self.last_detection_time = defaultdict(lambda: None)
        
        # Variables pour le threading
        self.is_running = False
        self.current_frame = None
        self.lock = threading.Lock()
        
        # Compteur de frames
        self.frame_count = 0
        
        logger.info("FaceRecognitionEngine initialisé")
    
    def extract_face_embedding(self, face_img):
        """
        Extrait l'embedding d'une région faciale
        
        Args:
            face_img: Image du visage (numpy array)
            
        Returns:
            numpy.array: Vecteur d'embedding ou None
        """
        try:
            # DeepFace attend un chemin ou une image RGB
            if len(face_img.shape) == 2:
                face_img = cv2.cvtColor(face_img, cv2.COLOR_GRAY2RGB)
            elif face_img.shape[2] == 4:
                face_img = cv2.cvtColor(face_img, cv2.COLOR_BGRA2RGB)
            else:
                face_img = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)
            
            # Extraction de l'embedding
            embedding_objs = DeepFace.represent(
                img_path=face_img,
                model_name=self.model_name,
                detector_backend='skip',  # Visage déjà détecté
                enforce_detection=False
            )
            
            if embedding_objs and len(embedding_objs) > 0:
                return np.array(embedding_objs[0]['embedding'])
            return None
            
        except Exception as e:
            logger.error(f"Erreur extraction embedding: {str(e)}")
            return None
    
    def identify_face(self, face_embedding):
        """
        Identifie un visage à partir de son embedding
        
        Args:
            face_embedding: Vecteur d'embedding du visage
            
        Returns:
            tuple: (employee, confidence) ou (None, None)
        """
        from core.services import FaceEmbeddingService
        
        service = FaceEmbeddingService()
        employee, distance = service.find_matching_employee(face_embedding)
        
        if employee:
            # Convertir la distance en score de confiance (0-1)
            confidence = max(0, 1 - distance)
            return employee, confidence
        
        return None, None
    
    def can_register_attendance(self, employee_id):
        """
        Vérifie si un employé peut être pointé (cooldown)
        
        Args:
            employee_id: ID de l'employé
            
        Returns:
            bool: True si le pointage est autorisé
        """
        last_time = self.last_detection_time.get(employee_id)
        
        if last_time is None:
            return True
        
        time_elapsed = datetime.now() - last_time
        return time_elapsed >= timedelta(minutes=self.cooldown_minutes)
    
    def register_detection(self, employee_id):
        """
        Enregistre l'heure de détection d'un employé
        
        Args:
            employee_id: ID de l'employé
        """
        self.last_detection_time[employee_id] = datetime.now()
    
    def process_frame(self, frame):
        """
        Traite une frame pour détecter et identifier les visages
        
        Args:
            frame: Image à traiter (numpy array)
            
        Returns:
            tuple: (frame annotée, liste des détections)
        """
        detections = []
        
        # Convertir en niveaux de gris pour la détection
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Détection des visages avec Haar Cascade
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(50, 50)
        )
        
        if len(faces) == 0:
            return frame, detections
        
        for (x, y, w, h) in faces:
            # Extraire la région du visage avec un peu de marge
            margin = 20
            y1 = max(0, y - margin)
            y2 = min(frame.shape[0], y + h + margin)
            x1 = max(0, x - margin)
            x2 = min(frame.shape[1], x + w + margin)
            
            face_img = frame[y1:y2, x1:x2]
            
            # Ne traiter qu'une frame sur N pour économiser le CPU
            if self.frame_count % self.frame_skip == 0:
                # Extraire l'embedding
                embedding = self.extract_face_embedding(face_img)
                
                if embedding is not None:
                    # Identifier la personne
                    employee, confidence = self.identify_face(embedding)
                    
                    if employee:
                        detections.append({
                            'employee': employee,
                            'confidence': confidence,
                            'bbox': {'x': x, 'y': y, 'w': w, 'h': h}
                        })
                        
                        # Dessiner le rectangle et le nom
                        color = (0, 255, 0)  # Vert pour identification réussie
                        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                        
                        # Texte avec le nom et la confiance
                        text = f"{employee.full_name} ({confidence:.2f})"
                        cv2.putText(
                            frame, text, (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2
                        )
                    else:
                        # Visage non reconnu
                        color = (0, 0, 255)  # Rouge
                        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                        cv2.putText(
                            frame, "Inconnu", (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2
                        )
            else:
                # Frame sautée - juste dessiner un rectangle basique
                color = (255, 255, 0)  # Jaune
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        
        return frame, detections
    
    def start_camera_stream(self, camera_source=0, callback=None):
        """
        Démarre le flux vidéo avec reconnaissance
        
        Args:
            camera_source: Index de la caméra ou URL de flux IP
            callback: Fonction appelée lors d'une détection (employee, confidence)
        """
        self.is_running = True
        
        def stream_thread():
            cap = cv2.VideoCapture(camera_source)
            
            if not cap.isOpened():
                logger.error("Impossible d'ouvrir la caméra")
                return
            
            logger.info("Flux caméra démarré")
            
            while self.is_running:
                success, frame = cap.read()
                
                if not success:
                    logger.warning("Erreur lecture frame")
                    break
                
                self.frame_count += 1
                
                # Traiter la frame
                processed_frame, detections = self.process_frame(frame)
                
                # Mettre à jour la frame courante (thread-safe)
                with self.lock:
                    self.current_frame = processed_frame.copy()
                
                # Traiter les détections
                for detection in detections:
                    employee = detection['employee']
                    confidence = detection['confidence']
                    
                    # Vérifier le cooldown
                    if self.can_register_attendance(employee.id):
                        if callback:
                            callback(employee, confidence)
                        self.register_detection(employee.id)
                
                # Petit délai pour ne pas surcharger le CPU
                time.sleep(0.03)  # ~30 FPS
            
            cap.release()
            logger.info("Flux caméra arrêté")
        
        # Lancer le thread
        thread = threading.Thread(target=stream_thread, daemon=True)
        thread.start()
    
    def stop_camera_stream(self):
        """Arrête le flux vidéo"""
        self.is_running = False
        logger.info("Arrêt du flux vidéo demandé")
    
    def get_current_frame(self):
        """
        Récupère la frame courante (thread-safe)
        
        Returns:
            numpy.array: Frame courante ou None
        """
        with self.lock:
            if self.current_frame is not None:
                return self.current_frame.copy()
        return None


# Instance globale du moteur
_engine_instance = None
_engine_lock = threading.Lock()


def get_engine_instance():
    """
    Récupère l'instance singleton du moteur de reconnaissance
    
    Returns:
        FaceRecognitionEngine: Instance du moteur
    """
    global _engine_instance
    
    with _engine_lock:
        if _engine_instance is None:
            _engine_instance = FaceRecognitionEngine()
        return _engine_instance
