"""
File d'attente offline pour stocker les pointages localement
"""
import sqlite3
import json
import uuid
import logging
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class OfflineQueue:
    """
    Stockage local SQLite des pointages en attente de synchronisation
    """
    
    def __init__(self, db_path: str = 'data/offline.db'):
        """
        Args:
            db_path: Chemin vers la base SQLite
        """
        # Créer le dossier data/ si nécessaire
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        self.db_path = db_path
        self.conn = None
        self._init_db()
    
    def _init_db(self):
        """Initialise la base de données SQLite"""
        try:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row  # Accès par nom de colonne
            
            cursor = self.conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS offline_attendances (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    offline_id TEXT UNIQUE NOT NULL,
                    employee_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    attendance_type TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    status TEXT DEFAULT 'NORMAL',
                    created_at TEXT NOT NULL,
                    synced INTEGER DEFAULT 0,
                    sync_attempts INTEGER DEFAULT 0,
                    last_sync_attempt TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_synced 
                ON offline_attendances(synced)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_offline_id 
                ON offline_attendances(offline_id)
            ''')
            
            self.conn.commit()
            logger.info(f"✅ Base offline initialisée: {self.db_path}")
        
        except Exception as e:
            logger.error(f"❌ Erreur init DB: {e}")
            raise
    
    def push(self, attendance_data: dict) -> str:
        """
        Ajoute un pointage à la file d'attente
        
        Args:
            attendance_data: {
                'employee_id': str,
                'timestamp': str (ISO),
                'type': str,
                'confidence': float,
                'status': str
            }
        
        Returns:
            offline_id: UUID généré
        """
        try:
            offline_id = str(uuid.uuid4())
            
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO offline_attendances (
                    offline_id,
                    employee_id,
                    timestamp,
                    attendance_type,
                    confidence,
                    status,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                offline_id,
                attendance_data.get('employee_id'),
                attendance_data.get('timestamp'),
                attendance_data.get('type', 'ENTRÉE'),
                attendance_data.get('confidence', 0.0),
                attendance_data.get('status', 'NORMAL'),
                datetime.now().isoformat()
            ))
            
            self.conn.commit()
            
            logger.info(f"💾 Pointage sauvegardé localement: {offline_id}")
            return offline_id
        
        except sqlite3.IntegrityError:
            logger.warning(f"⚠️ Doublon détecté: {offline_id}")
            return offline_id
        
        except Exception as e:
            logger.error(f"❌ Erreur push: {e}")
            raise
    
    def pop_all(self, limit: int = 100) -> List[Dict]:
        """
        Récupère tous les pointages non synchronisés
        
        Args:
            limit: Nombre maximum de pointages à retourner
        
        Returns:
            Liste de dicts avec les pointages
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                SELECT 
                    id,
                    offline_id,
                    employee_id,
                    timestamp,
                    attendance_type,
                    confidence,
                    status,
                    created_at,
                    sync_attempts
                FROM offline_attendances
                WHERE synced = 0
                ORDER BY created_at ASC
                LIMIT ?
            ''', (limit,))
            
            rows = cursor.fetchall()
            
            attendances = []
            for row in rows:
                attendances.append({
                    'id': row['id'],
                    'offline_id': row['offline_id'],
                    'employee_id': row['employee_id'],
                    'timestamp': row['timestamp'],
                    'type': row['attendance_type'],
                    'confidence': row['confidence'],
                    'status': row['status'],
                    'sync_attempts': row['sync_attempts']
                })
            
            logger.info(f"📤 {len(attendances)} pointages à synchroniser")
            return attendances
        
        except Exception as e:
            logger.error(f"❌ Erreur pop_all: {e}")
            return []
    
    def mark_synced(self, offline_ids: List[str]):
        """
        Marque des pointages comme synchronisés
        
        Args:
            offline_ids: Liste des UUIDs à marquer
        """
        try:
            cursor = self.conn.cursor()
            
            placeholders = ','.join(['?'] * len(offline_ids))
            cursor.execute(f'''
                UPDATE offline_attendances
                SET synced = 1, last_sync_attempt = ?
                WHERE offline_id IN ({placeholders})
            ''', [datetime.now().isoformat()] + offline_ids)
            
            self.conn.commit()
            
            logger.info(f"✅ {len(offline_ids)} pointages marqués comme synchronisés")
        
        except Exception as e:
            logger.error(f"❌ Erreur mark_synced: {e}")
    
    def increment_attempts(self, offline_ids: List[str]):
        """
        Incrémente le compteur de tentatives pour des pointages
        
        Args:
            offline_ids: Liste des UUIDs
        """
        try:
            cursor = self.conn.cursor()
            
            placeholders = ','.join(['?'] * len(offline_ids))
            cursor.execute(f'''
                UPDATE offline_attendances
                SET 
                    sync_attempts = sync_attempts + 1,
                    last_sync_attempt = ?
                WHERE offline_id IN ({placeholders})
            ''', [datetime.now().isoformat()] + offline_ids)
            
            self.conn.commit()
        
        except Exception as e:
            logger.error(f"❌ Erreur increment_attempts: {e}")
    
    def get_pending_count(self) -> int:
        """
        Retourne le nombre de pointages en attente
        
        Returns:
            Nombre de pointages non synchronisés
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                SELECT COUNT(*) as count
                FROM offline_attendances
                WHERE synced = 0
            ''')
            
            row = cursor.fetchone()
            return row['count'] if row else 0
        
        except Exception as e:
            logger.error(f"❌ Erreur get_pending_count: {e}")
            return 0
    
    def cleanup_old(self, days: int = 30):
        """
        Supprime les pointages synchronisés de plus de X jours
        
        Args:
            days: Nombre de jours à conserver
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                DELETE FROM offline_attendances
                WHERE synced = 1
                AND datetime(last_sync_attempt) < datetime('now', ? || ' days')
            ''', (f'-{days}',))
            
            deleted = cursor.rowcount
            self.conn.commit()
            
            if deleted > 0:
                logger.info(f"🗑️ {deleted} anciens pointages supprimés")
        
        except Exception as e:
            logger.error(f"❌ Erreur cleanup_old: {e}")
    
    def get_stats(self) -> dict:
        """
        Retourne les statistiques de la file d'attente
        
        Returns:
            Dict avec statistiques
        """
        try:
            cursor = self.conn.cursor()
            
            cursor.execute('''
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN synced = 0 THEN 1 ELSE 0 END) as pending,
                    SUM(CASE WHEN synced = 1 THEN 1 ELSE 0 END) as synced,
                    MAX(sync_attempts) as max_attempts
                FROM offline_attendances
            ''')
            
            row = cursor.fetchone()
            
            return {
                'total': row['total'] or 0,
                'pending': row['pending'] or 0,
                'synced': row['synced'] or 0,
                'max_attempts': row['max_attempts'] or 0
            }
        
        except Exception as e:
            logger.error(f"❌ Erreur get_stats: {e}")
            return {}
    
    def close(self):
        """Ferme la connexion SQLite"""
        if self.conn:
            self.conn.close()
            logger.info("Base offline fermée")
    
    def __del__(self):
        """Destructeur"""
        self.close()
