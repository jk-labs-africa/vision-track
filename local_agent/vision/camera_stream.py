"""
Gestion flexible des flux caméra (Webcam / IP)
"""
import cv2
import logging
from typing import Optional, Tuple
import numpy as np

logger = logging.getLogger(__name__)


class CameraStream:
    """
    Classe pour gérer différentes sources de caméra:
    - Webcam USB (index 0, 1, 2...)
    - Caméra IP/WiFi (URL RTSP, HTTP)
    - Fichier vidéo (pour tests)
    """
    
    def __init__(self, config: dict):
        """
        Args:
            config: {
                'source_type': 'webcam' | 'ip' | 'video',
                'webcam_index': 0,
                'ip_url': 'rtsp://admin:pass@192.168.1.100:554/stream',
                'video_path': 'test.mp4',
                'fallback_webcam': True,
                'reconnect_attempts': 3,
                'reconnect_delay': 2
            }
        """
        self.config = config
        self.source_type = config.get('source_type', 'webcam')
        self.cap = None
        self.is_connected = False
        self.frame_count = 0
        
        # Paramètres de reconnexion
        self.reconnect_attempts = config.get('reconnect_attempts', 3)
        self.reconnect_delay = config.get('reconnect_delay', 2)
        
    def connect(self) -> bool:
        """
        Établit la connexion à la source vidéo
        
        Returns:
            True si connexion réussie, False sinon
        """
        logger.info(f"Tentative de connexion: {self.source_type}")
        
        if self.source_type == 'webcam':
            return self._connect_webcam()
        
        elif self.source_type == 'ip':
            return self._connect_ip()
        
        elif self.source_type == 'video':
            return self._connect_video()
        
        else:
            logger.error(f"Type de source inconnu: {self.source_type}")
            return False
    
    def _connect_webcam(self) -> bool:
        """Connexion à une webcam USB"""
        index = self.config.get('webcam_index', 0)
        
        try:
            self.cap = cv2.VideoCapture(index)
            
            if not self.cap.isOpened():
                raise RuntimeError(f"Impossible d'ouvrir la webcam {index}")
            
            # Configure la résolution
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            self.is_connected = True
            logger.info(f"✅ Webcam {index} connectée")
            return True
        
        except Exception as e:
            logger.error(f"❌ Erreur webcam: {e}")
            return False
    
    def _connect_ip(self) -> bool:
        """
        Connexion à une caméra IP (RTSP/HTTP)
        Supporte Tapo C200, Hikvision, Dahua, etc.
        """
        ip_url = self.config.get('ip_url')
        
        if not ip_url:
            logger.error("URL de caméra IP non fournie")
            return self._fallback_to_webcam()
        
        try:
            logger.info(f"Connexion à {ip_url}...")
            self.cap = cv2.VideoCapture(ip_url)
            
            # Attend quelques secondes pour la connexion
            import time
            time.sleep(2)
            
            if not self.cap.isOpened():
                raise RuntimeError("Connexion IP impossible")
            
            # Test de lecture
            ret, frame = self.cap.read()
            if not ret or frame is None:
                raise RuntimeError("Impossible de lire le flux IP")
            
            self.is_connected = True
            logger.info(f"✅ Caméra IP connectée")
            return True
        
        except Exception as e:
            logger.error(f"❌ Erreur caméra IP: {e}")
            return self._fallback_to_webcam()
    
    def _connect_video(self) -> bool:
        """Connexion à un fichier vidéo (pour tests)"""
        video_path = self.config.get('video_path')
        
        if not video_path:
            logger.error("Chemin vidéo non fourni")
            return False
        
        try:
            self.cap = cv2.VideoCapture(video_path)
            
            if not self.cap.isOpened():
                raise RuntimeError(f"Impossible d'ouvrir {video_path}")
            
            self.is_connected = True
            logger.info(f"✅ Vidéo chargée: {video_path}")
            return True
        
        except Exception as e:
            logger.error(f"❌ Erreur vidéo: {e}")
            return False
    
    def _fallback_to_webcam(self) -> bool:
        """Basculement automatique sur webcam en cas d'échec IP"""
        if not self.config.get('fallback_webcam', False):
            return False
        
        logger.warning("⚠️ Basculement sur webcam de secours...")
        self.source_type = 'webcam'
        return self._connect_webcam()
    
    def read_frame(self) -> Tuple[bool, Optional[np.ndarray]]:
        """
        Lit une frame de la caméra
        
        Returns:
            (success, frame): Tuple avec statut et frame
        """
        if not self.is_connected or self.cap is None:
            return False, None
        
        try:
            ret, frame = self.cap.read()
            
            if ret:
                self.frame_count += 1
                return True, frame
            else:
                logger.warning("Frame vide reçue")
                return False, None
        
        except Exception as e:
            logger.error(f"Erreur lecture frame: {e}")
            self.is_connected = False
            return False, None
    
    def is_alive(self) -> bool:
        """
        Vérifie si le flux est toujours actif
        
        Returns:
            True si actif, False sinon
        """
        return self.is_connected and self.cap is not None and self.cap.isOpened()
    
    def reconnect(self) -> bool:
        """
        Tente de reconnecter automatiquement
        
        Returns:
            True si reconnexion réussie
        """
        logger.info("Tentative de reconnexion...")
        
        self.disconnect()
        
        import time
        for attempt in range(1, self.reconnect_attempts + 1):
            logger.info(f"Tentative {attempt}/{self.reconnect_attempts}")
            
            if self.connect():
                return True
            
            if attempt < self.reconnect_attempts:
                time.sleep(self.reconnect_delay)
        
        logger.error("❌ Reconnexion échouée")
        return False
    
    def disconnect(self):
        """Ferme proprement la connexion"""
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        
        self.is_connected = False
        logger.info("Caméra déconnectée")
    
    def get_info(self) -> dict:
        """
        Retourne les informations de la caméra
        
        Returns:
            Dict avec FPS, résolution, etc.
        """
        if not self.is_alive():
            return {}
        
        return {
            'source_type': self.source_type,
            'width': int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fps': int(self.cap.get(cv2.CAP_PROP_FPS)),
            'frames_read': self.frame_count,
            'is_connected': self.is_connected
        }
    
    def __del__(self):
        """Destructeur pour libérer les ressources"""
        self.disconnect()


# Exemples d'URL RTSP pour différentes caméras IP:
"""
Tapo C200 (TP-Link):
rtsp://admin:your_password@192.168.1.100:554/stream1
rtsp://admin:your_password@192.168.1.100:554/stream2  (basse qualité)

Hikvision:
rtsp://admin:password@192.168.1.64:554/Streaming/Channels/101

Dahua:
rtsp://admin:password@192.168.1.108:554/cam/realmonitor?channel=1&subtype=0

Generic RTSP:
rtsp://username:password@ip:port/path

HTTP Stream:
http://192.168.1.100:8080/video
"""
