"""
Point d'entrée principal de l'Agent Local VisionTrack
"""
import cv2
import json
import logging
import sys
import uuid
import time
from pathlib import Path
from datetime import datetime

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('agent.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

# Imports locaux
from vision.camera_stream import CameraStream
from vision.face_engine import FaceRecognitionEngine
from sync.cloud_api import CloudAPI
from sync.offline_queue import OfflineQueue
from sync.auto_sync import AutoSync


class VisionTrackAgent:
    """
    Agent Local VisionTrack
    Gère la caméra, la reconnaissance faciale et la synchronisation cloud
    """
    
    def __init__(self, config_path: str = 'settings.json'):
        """
        Args:
            config_path: Chemin vers le fichier de configuration
        """
        logger.info("=" * 60)
        logger.info("🚀 DÉMARRAGE AGENT VISIONTRACK")
        logger.info("=" * 60)
        
        # Charger la configuration
        self.config = self._load_config(config_path)
        
        # Générer ou charger device_id
        self.device_id = self._get_device_id()
        
        # Initialiser les composants
        self.camera = None
        self.face_engine = None
        self.cloud_api = None
        self.offline_queue = None
        self.auto_sync = None
        
        self.is_running = False
        
        logger.info(f"✅ Agent initialisé (Device ID: {self.device_id})")
    
    def _load_config(self, config_path: str) -> dict:
        """Charge le fichier de configuration JSON"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            logger.info(f"✅ Configuration chargée: {config_path}")
            return config
        
        except FileNotFoundError:
            logger.error(f"❌ Fichier de configuration introuvable: {config_path}")
            sys.exit(1)
        
        except json.JSONDecodeError as e:
            logger.error(f"❌ Erreur de parsing JSON: {e}")
            sys.exit(1)
    
    def _get_device_id(self) -> str:
        """Génère ou récupère l'ID unique de l'agent"""
        device_id_file = Path('data/device_id.txt')
        
        # Créer le dossier data/ si nécessaire
        device_id_file.parent.mkdir(parents=True, exist_ok=True)
        
        if device_id_file.exists():
            device_id = device_id_file.read_text().strip()
            logger.info(f"📱 Device ID existant: {device_id}")
        else:
            device_id = str(uuid.uuid4())
            device_id_file.write_text(device_id)
            logger.info(f"📱 Nouveau Device ID généré: {device_id}")
        
        return device_id
    
    def initialize_components(self):
        """Initialise tous les composants de l'agent"""
        logger.info("🔧 Initialisation des composants...")
        
        # 1. API Cloud
        self.cloud_api = CloudAPI(self.config['company'])
        
        # 2. File d'attente offline
        self.offline_queue = OfflineQueue()
        
        # 3. Moteur de reconnaissance
        self.face_engine = FaceRecognitionEngine(self.config['recognition'])
        
        # 4. Caméra
        self.camera = CameraStream(self.config['camera'])
        
        # 5. Synchronisation automatique
        self.auto_sync = AutoSync(
            self.cloud_api,
            self.offline_queue,
            self.config['sync']
        )
        
        # Callbacks
        self.auto_sync.on_online = self._on_cloud_online
        self.auto_sync.on_offline = self._on_cloud_offline
        self.auto_sync.on_sync_success = self._on_sync_success
        
        logger.info("✅ Tous les composants initialisés")
    
    def start(self):
        """Démarre l'agent"""
        logger.info("🚀 Démarrage de l'agent...")
        
        # Initialiser
        self.initialize_components()
        
        # Enregistrer l'agent auprès du cloud
        self._register_agent()
        
        # Télécharger les employés
        if not self._sync_employees():
            logger.warning("⚠️ Impossible de télécharger les employés - Poursuite en mode offline")
        
        # Démarrer la synchronisation automatique
        if self.config['sync'].get('auto_sync_on_start', True):
            self.auto_sync.start(self.device_id)
        
        # Connecter la caméra
        if not self.camera.connect():
            logger.error("❌ Impossible de connecter la caméra")
            return False
        
        # Démarrer la boucle principale
        self.is_running = True
        self._main_loop()
        
        return True
    
    def _register_agent(self):
        """Enregistre l'agent sur le cloud"""
        device_info = {
            'device_id': self.device_id,
            'device_name': self.config['agent'].get('device_name', 'Agent Local'),
            'camera_type': 'IP' if self.config['camera']['source_type'] == 'ip' else 'WEBCAM'
        }
        
        result = self.cloud_api.register_agent(device_info)
        
        if result and result.get('success'):
            logger.info("✅ Agent enregistré sur le cloud")
        else:
            logger.warning("⚠️ Impossible d'enregistrer l'agent - Mode offline")
    
    def _sync_employees(self) -> bool:
        """Télécharge les employés depuis le cloud"""
        logger.info("📥 Synchronisation des employés...")
        
        result = self.cloud_api.fetch_employees()
        
        if result and result.get('success'):
            employees = result.get('employees', [])
            self.face_engine.load_embeddings(employees)
            logger.info(f"✅ {len(employees)} employés synchronisés")
            return True
        
        return False
    
    def _main_loop(self):
        """Boucle principale de traitement vidéo"""
        logger.info("🎥 Boucle principale démarrée")
        
        fps_start = time.time()
        fps_count = 0
        fps = 0
        
        while self.is_running:
            try:
                # Lire une frame
                ret, frame = self.camera.read_frame()
                
                if not ret or frame is None:
                    logger.warning("⚠️ Frame invalide - Tentative de reconnexion...")
                    if not self.camera.reconnect():
                        logger.error("❌ Reconnexion impossible")
                        break
                    continue
                
                # Traiter la frame
                annotated_frame, detections = self.face_engine.process_frame(frame)
                
                # Gérer les détections
                for detection in detections:
                    self._handle_detection(detection)
                
                # Calculer le FPS
                fps_count += 1
                if fps_count >= 30:
                    fps = fps_count / (time.time() - fps_start)
                    fps_start = time.time()
                    fps_count = 0
                
                # Afficher le FPS
                if self.config['display'].get('show_fps', True):
                    cv2.putText(
                        annotated_frame,
                        f"FPS: {fps:.1f}",
                        (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 255, 0),
                        2
                    )
                
                # Afficher les stats de synchronisation
                pending = self.offline_queue.get_pending_count()
                if pending > 0:
                    cv2.putText(
                        annotated_frame,
                        f"En attente de sync: {pending}",
                        (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (0, 165, 255),
                        2
                    )
                
                # Afficher la frame
                if self.config['agent'].get('enable_gui', True):
                    cv2.imshow('VisionTrack Agent Local', annotated_frame)
                    
                    # Quitter avec 'q'
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        logger.info("👋 Arrêt demandé par l'utilisateur")
                        break
            
            except KeyboardInterrupt:
                logger.info("👋 Interruption clavier")
                break
            
            except Exception as e:
                logger.error(f"❌ Erreur dans main_loop: {e}", exc_info=True)
                time.sleep(1)
        
        self.stop()
    
    def _handle_detection(self, detection: dict):
        """
        Gère une détection de visage
        
        Args:
            detection: {
                'employee_id': str,
                'full_name': str,
                'confidence': float,
                'can_register': bool
            }
        """
        if not detection.get('can_register', False):
            full_name = detection.get('full_name', 'Inconnu')
            logger.debug(f"⏳ {full_name} en cooldown - Pointage ignoré")
            return  # Cooldown actif
        
        employee_id = detection['employee_id']
        confidence = detection['confidence']
        full_name = detection['full_name']
        
        logger.info(f"👤 Détection: {full_name} (confiance: {confidence:.2f})")
        
        # Enregistrer le cooldown
        self.face_engine.register_detection(employee_id)
        
        # Déterminer le type de pointage automatiquement
        attendance_type = None
        if self.cloud_api.is_online():
            # Demander au serveur le prochain type
            attendance_type = self.cloud_api.get_next_attendance_type(employee_id)
            if attendance_type:
                logger.info(f"📊 Type automatique: {attendance_type}")
        
        # Préparer les données du pointage
        attendance_data = {
            'employee_id': employee_id,
            'timestamp': datetime.now().isoformat(),
            'confidence': confidence,
            'offline_id': f"{self.device_id}_{uuid.uuid4().hex[:8]}"
        }
        
        # Ajouter le type seulement si déterminé
        if attendance_type:
            attendance_data['type'] = attendance_type
        # Sinon, le serveur le déterminera automatiquement
        
        # Essayer d'envoyer au cloud (avec auto_type=True)
        if self.cloud_api.is_online():
            result = self.cloud_api.log_attendance(attendance_data, auto_type=True)
            
            if result and result.get('success'):
                logger.info(f"✅ Pointage envoyé au cloud: {full_name}")
                self._play_success_sound()
                return
        
        # Mode offline : stocker localement (avec type par défaut ENTRÉE)
        if 'type' not in attendance_data:
            attendance_data['type'] = 'ENTRÉE'
        offline_id = self.offline_queue.push(attendance_data)
        logger.info(f"💾 Pointage sauvegardé localement (ID: {offline_id})")
        self._play_success_sound()
    
    def _play_success_sound(self):
        """Joue un son de confirmation"""
        if not self.config['agent'].get('enable_sound', True):
            return
        
        # Son simple avec print (à remplacer par une vraie lib audio)
        print("\a")  # Beep système
    
    def _on_cloud_online(self):
        """Callback quand le cloud redevient accessible"""
        logger.info("✅ Mode ONLINE activé")
        
        # Resynchroniser les employés
        self._sync_employees()
    
    def _on_cloud_offline(self):
        """Callback quand le cloud devient inaccessible"""
        logger.warning("⚠️ Mode OFFLINE activé")
    
    def _on_sync_success(self, count: int):
        """Callback quand une synchronisation réussit"""
        logger.info(f"✅ Synchronisation réussie: {count} pointages")
    
    def stop(self):
        """Arrête proprement l'agent"""
        logger.info("🛑 Arrêt de l'agent...")
        
        self.is_running = False
        
        # Arrêter la synchronisation
        if self.auto_sync:
            self.auto_sync.stop()
        
        # Fermer la caméra
        if self.camera:
            self.camera.disconnect()
        
        # Fermer la base offline
        if self.offline_queue:
            self.offline_queue.close()
        
        # Fermer les fenêtres OpenCV
        cv2.destroyAllWindows()
        
        logger.info("✅ Agent arrêté proprement")
        logger.info("=" * 60)


def main():
    """Point d'entrée principal"""
    try:
        agent = VisionTrackAgent('settings.json')
        agent.start()
    
    except Exception as e:
        logger.error(f"❌ Erreur fatale: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
