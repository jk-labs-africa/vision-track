"""
Client API pour communication avec le Cloud
"""
import requests
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class CloudAPI:
    """
    Client pour communiquer avec le portail Cloud
    """
    
    def __init__(self, config: dict):
        """
        Args:
            config: {
                'api_key': 'VT_xxxxxxxxx',
                'cloud_url': 'https://visiontrack-cloud.com',
                'timeout': 10,
                'verify_ssl': True
            }
        """
        self.api_key = config.get('api_key')
        self.base_url = config.get('cloud_url', '').rstrip('/')
        self.timeout = config.get('timeout', 10)
        self.verify_ssl = config.get('verify_ssl', True)
        
        # Session réutilisable
        self.session = requests.Session()
        self.session.headers.update({
            'X-API-Key': self.api_key,
            'Content-Type': 'application/json'
        })
        
        self._is_online = None
        self._last_check = None
    
    def is_online(self) -> bool:
        """
        Vérifie rapidement si le cloud est accessible
        
        Returns:
            True si connexion OK
        """
        try:
            response = self.session.get(
                f'{self.base_url}/api/v1/health/',
                timeout=3,
                verify=self.verify_ssl
            )
            
            self._is_online = response.status_code == 200
            self._last_check = datetime.now()
            
            return self._is_online
        
        except Exception as e:
            logger.warning(f"⚠️ Cloud inaccessible: {e}")
            self._is_online = False
            return False
    
    def fetch_employees(self) -> Optional[Dict]:
        """
        Télécharge la liste des employés avec embeddings
        
        Returns:
            {
                'success': bool,
                'employees': [...],
                'total': int,
                'last_sync': str
            }
        """
        try:
            logger.info("📥 Téléchargement des employés...")
            
            response = self.session.get(
                f'{self.base_url}/api/v1/sync/employees/',
                timeout=self.timeout,
                verify=self.verify_ssl
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"✅ {data.get('total', 0)} employés reçus")
                return data
            else:
                logger.error(f"❌ Erreur HTTP {response.status_code}: {response.text}")
                return None
        
        except requests.exceptions.Timeout:
            logger.error("❌ Timeout lors du téléchargement")
            return None
        
        except Exception as e:
            logger.error(f"❌ Erreur fetch_employees: {e}")
            return None
    
    def log_attendance(self, attendance_data: dict, auto_type: bool = True) -> Optional[Dict]:
        """
        Envoie un pointage au cloud
        
        Args:
            attendance_data: {
                'employee_id': str,
                'timestamp': str (ISO),
                'type': 'ENTRÉE' | 'SORTIE',  // Optionnel si auto_type=True
                'confidence': float,
                'offline_id': str (UUID local)
            }
            auto_type: Si True et type absent, le serveur détermine automatiquement
        
        Returns:
            {
                'success': bool,
                'attendance_id': str,
                'message': str
            }
        """
        try:
            # Si auto_type et pas de type fourni, laisser le serveur décider
            if auto_type and 'type' not in attendance_data:
                logger.info(f"📤 Envoi pointage avec type automatique: {attendance_data.get('employee_id')}")
            else:
                logger.info(f"📤 Envoi pointage: {attendance_data.get('employee_id')}")
            
            response = self.session.post(
                f'{self.base_url}/api/v1/log/attendance/',
                json=attendance_data,
                timeout=self.timeout,
                verify=self.verify_ssl
            )
            
            if response.status_code == 201:
                data = response.json()
                logger.info(f"✅ Pointage enregistré: {data.get('attendance_id')}")
                return data
            else:
                logger.error(f"❌ Erreur HTTP {response.status_code}: {response.text}")
                return None
        
        except requests.exceptions.Timeout:
            logger.error("❌ Timeout lors de l'envoi")
            return None
        
        except Exception as e:
            logger.error(f"❌ Erreur log_attendance: {e}")
            return None
    
    def get_next_attendance_type(self, employee_id: str) -> Optional[str]:
        """
        Récupère le prochain type de pointage pour un employé
        
        Args:
            employee_id: Matricule de l'employé
        
        Returns:
            'ENTRÉE' ou 'SORTIE', ou None si erreur
        """
        try:
            response = self.session.get(
                f'{self.base_url}/api/v1/attendance/next-type/',
                params={'employee_id': employee_id},
                timeout=self.timeout,
                verify=self.verify_ssl
            )
            
            if response.status_code == 200:
                data = response.json()
                next_type = data.get('next_type')
                logger.debug(f"Prochain type pour {employee_id}: {next_type}")
                return next_type
            else:
                logger.warning(f"⚠️ Impossible de déterminer le type: HTTP {response.status_code}")
                return None
        
        except Exception as e:
            logger.error(f"❌ Erreur get_next_attendance_type: {e}")
            return None
    
    def sync_batch(self, attendances: List[dict]) -> Optional[Dict]:
        """
        Synchronise plusieurs pointages en batch
        
        Args:
            attendances: Liste de dicts attendance_data
        
        Returns:
            {
                'success': bool,
                'created': int,
                'errors': [...]
            }
        """
        try:
            logger.info(f"📤 Synchronisation batch: {len(attendances)} pointages")
            
            response = self.session.post(
                f'{self.base_url}/api/v1/sync/batch/',
                json={'attendances': attendances},
                timeout=self.timeout * 2,  # Plus de temps pour batch
                verify=self.verify_ssl
            )
            
            if response.status_code == 201:
                data = response.json()
                logger.info(f"✅ {data.get('created')} pointages synchronisés")
                if data.get('errors'):
                    logger.warning(f"⚠️ {len(data['errors'])} erreurs")
                return data
            else:
                logger.error(f"❌ Erreur HTTP {response.status_code}")
                return None
        
        except Exception as e:
            logger.error(f"❌ Erreur sync_batch: {e}")
            return None
    
    def register_agent(self, device_info: dict) -> Optional[Dict]:
        """
        Enregistre l'agent local auprès du cloud
        
        Args:
            device_info: {
                'device_name': str,
                'device_id': str,
                'ip_address': str,
                'camera_type': 'WEBCAM' | 'IP'
            }
        
        Returns:
            {
                'success': bool,
                'agent': {...},
                'created': bool
            }
        """
        try:
            logger.info(f"🔗 Enregistrement agent: {device_info.get('device_name')}")
            
            response = self.session.post(
                f'{self.base_url}/api/v1/agent/register/',
                json=device_info,
                timeout=self.timeout,
                verify=self.verify_ssl
            )
            
            if response.status_code in [200, 201]:
                data = response.json()
                logger.info(f"✅ Agent {'créé' if data.get('created') else 'mis à jour'}")
                return data
            else:
                logger.error(f"❌ Erreur HTTP {response.status_code}")
                return None
        
        except Exception as e:
            logger.error(f"❌ Erreur register_agent: {e}")
            return None
    
    def send_heartbeat(self, device_id: str, status: dict = None) -> bool:
        """
        Envoie un signal de vie au cloud
        
        Args:
            device_id: UUID de l'agent
            status: Infos supplémentaires optionnelles
        
        Returns:
            True si heartbeat reçu
        """
        try:
            payload = {
                'device_id': device_id,
                'status': status or {}
            }
            
            response = self.session.post(
                f'{self.base_url}/api/v1/agent/heartbeat/',
                json=payload,
                timeout=5,
                verify=self.verify_ssl
            )
            
            return response.status_code == 200
        
        except Exception:
            return False
    
    def get_company_info(self) -> Optional[Dict]:
        """
        Récupère les informations de l'entreprise
        
        Returns:
            {
                'success': bool,
                'company': {
                    'name': str,
                    'subscription_status': str,
                    'max_employees': int,
                    'employee_count': int
                }
            }
        """
        try:
            response = self.session.get(
                f'{self.base_url}/api/v1/company/info/',
                timeout=self.timeout,
                verify=self.verify_ssl
            )
            
            if response.status_code == 200:
                return response.json()
            return None
        
        except Exception as e:
            logger.error(f"❌ Erreur get_company_info: {e}")
            return None
