"""
Synchronisation automatique en arrière-plan
"""
import threading
import time
import logging
from datetime import datetime
from typing import Callable, Optional

from .cloud_api import CloudAPI
from .offline_queue import OfflineQueue

logger = logging.getLogger(__name__)


class AutoSync:
    """
    Gestionnaire de synchronisation automatique en arrière-plan
    """
    
    def __init__(
        self,
        cloud_api: CloudAPI,
        offline_queue: OfflineQueue,
        config: dict
    ):
        """
        Args:
            cloud_api: Instance CloudAPI
            offline_queue: Instance OfflineQueue
            config: Configuration sync
        """
        self.cloud_api = cloud_api
        self.offline_queue = offline_queue
        
        self.check_interval = config.get('check_interval_seconds', 30)
        self.retry_attempts = config.get('retry_attempts', 3)
        self.heartbeat_interval = config.get('heartbeat_interval_minutes', 5) * 60
        
        self.is_running = False
        self.sync_thread = None
        self.heartbeat_thread = None
        
        # Callbacks
        self.on_sync_success: Optional[Callable] = None
        self.on_sync_fail: Optional[Callable] = None
        self.on_online: Optional[Callable] = None
        self.on_offline: Optional[Callable] = None
        
        # État
        self.last_sync = None
        self.last_heartbeat = None
        self.is_online = False
        
        logger.info("✅ AutoSync initialisé")
    
    def start(self, device_id: str):
        """
        Démarre les threads de synchronisation
        
        Args:
            device_id: UUID de l'agent
        """
        if self.is_running:
            logger.warning("AutoSync déjà démarré")
            return
        
        self.is_running = True
        self.device_id = device_id
        
        # Thread de synchronisation
        self.sync_thread = threading.Thread(
            target=self._sync_loop,
            daemon=True,
            name="AutoSyncThread"
        )
        self.sync_thread.start()
        
        # Thread heartbeat
        self.heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            daemon=True,
            name="HeartbeatThread"
        )
        self.heartbeat_thread.start()
        
        logger.info("🚀 AutoSync démarré")
    
    def stop(self):
        """Arrête les threads de synchronisation"""
        self.is_running = False
        
        if self.sync_thread:
            self.sync_thread.join(timeout=5)
        
        if self.heartbeat_thread:
            self.heartbeat_thread.join(timeout=5)
        
        logger.info("🛑 AutoSync arrêté")
    
    def _sync_loop(self):
        """Boucle principale de synchronisation"""
        logger.info("🔄 Boucle de sync démarrée")
        
        while self.is_running:
            try:
                # Vérifier si le cloud est accessible
                if self.cloud_api.is_online():
                    if not self.is_online:
                        self._on_connection_restored()
                    
                    # Synchroniser les pointages en attente
                    self._perform_sync()
                else:
                    if self.is_online:
                        self._on_connection_lost()
                
                # Attendre avant la prochaine vérification
                time.sleep(self.check_interval)
            
            except Exception as e:
                logger.error(f"❌ Erreur dans sync_loop: {e}")
                time.sleep(self.check_interval)
    
    def _perform_sync(self):
        """Effectue la synchronisation des pointages"""
        pending_count = self.offline_queue.get_pending_count()
        
        if pending_count == 0:
            return
        
        logger.info(f"🔄 {pending_count} pointages à synchroniser")
        
        # Récupérer les pointages en attente
        attendances = self.offline_queue.pop_all(limit=100)
        
        if not attendances:
            return
        
        # Préparer les données pour l'API
        batch_data = []
        offline_ids = []
        
        for att in attendances:
            batch_data.append({
                'employee_id': att['employee_id'],
                'timestamp': att['timestamp'],
                'type': att['type'],
                'confidence': att['confidence'],
                'status': att['status'],
                'offline_id': att['offline_id']
            })
            offline_ids.append(att['offline_id'])
        
        # Envoyer en batch
        result = self.cloud_api.sync_batch(batch_data)
        
        if result and result.get('success'):
            # Marquer comme synchronisés
            self.offline_queue.mark_synced(offline_ids)
            self.last_sync = datetime.now()
            
            if self.on_sync_success:
                self.on_sync_success(result.get('created', 0))
        
        else:
            # Incrémenter les tentatives
            self.offline_queue.increment_attempts(offline_ids)
            
            if self.on_sync_fail:
                self.on_sync_fail(len(offline_ids))
    
    def _heartbeat_loop(self):
        """Boucle d'envoi de heartbeat"""
        logger.info("💓 Boucle heartbeat démarrée")
        
        while self.is_running:
            try:
                if self.is_online:
                    status = {
                        'pending_sync': self.offline_queue.get_pending_count(),
                        'last_sync': self.last_sync.isoformat() if self.last_sync else None
                    }
                    
                    success = self.cloud_api.send_heartbeat(
                        self.device_id,
                        status
                    )
                    
                    if success:
                        self.last_heartbeat = datetime.now()
                        logger.debug("💓 Heartbeat envoyé")
                
                time.sleep(self.heartbeat_interval)
            
            except Exception as e:
                logger.error(f"❌ Erreur dans heartbeat_loop: {e}")
                time.sleep(self.heartbeat_interval)
    
    def _on_connection_restored(self):
        """Callback quand la connexion est restaurée"""
        logger.info("✅ Connexion au cloud restaurée")
        self.is_online = True
        
        if self.on_online:
            self.on_online()
    
    def _on_connection_lost(self):
        """Callback quand la connexion est perdue"""
        logger.warning("⚠️ Connexion au cloud perdue - Mode offline activé")
        self.is_online = False
        
        if self.on_offline:
            self.on_offline()
    
    def force_sync(self):
        """Force une synchronisation immédiate"""
        logger.info("🔄 Synchronisation forcée")
        
        if self.cloud_api.is_online():
            self._perform_sync()
        else:
            logger.warning("⚠️ Cloud inaccessible, impossible de synchroniser")
    
    def get_stats(self) -> dict:
        """
        Retourne les statistiques de synchronisation
        
        Returns:
            Dict avec stats
        """
        queue_stats = self.offline_queue.get_stats()
        
        return {
            'is_online': self.is_online,
            'is_running': self.is_running,
            'last_sync': self.last_sync.isoformat() if self.last_sync else None,
            'last_heartbeat': self.last_heartbeat.isoformat() if self.last_heartbeat else None,
            'pending_attendances': queue_stats.get('pending', 0),
            'total_attendances': queue_stats.get('total', 0),
            'synced_attendances': queue_stats.get('synced', 0)
        }
