# Architecture VisionTrack Cloud + Agent Local

## 📁 Structure du Projet

```
visiontrack/
├── cloud_portal/               # PORTAIL CLOUD DJANGO
│   ├── companies/             # App multi-tenant
│   │   ├── models.py         # Company, Employee, Attendance
│   │   ├── views.py          # Dashboard views
│   │   ├── admin.py          # Admin interface
│   │   └── urls.py
│   │
│   ├── api/                   # API REST pour Agent Local
│   │   ├── serializers.py    # DRF Serializers
│   │   ├── views.py          # API Endpoints
│   │   ├── authentication.py # API Key Auth
│   │   └── urls.py
│   │
│   ├── templates/
│   │   └── cloud/
│   │       ├── dashboard.html
│   │       ├── employees.html
│   │       └── logs.html
│   │
│   └── static/
│       └── css/
│           └── cloud.css
│
├── local_agent/                # AGENT LOCAL PYTHON
│   ├── main.py               # Point d'entrée
│   ├── settings.json         # Configuration caméra
│   │
│   ├── vision/
│   │   ├── camera_stream.py  # Gestion webcam/IP
│   │   ├── face_engine.py    # Détection + reconnaissance
│   │   └── cooldown.py       # Anti-double pointage
│   │
│   ├── sync/
│   │   ├── cloud_api.py      # Communication avec Cloud
│   │   ├── offline_queue.py  # Stockage local SQLite
│   │   └── auto_sync.py      # Sync automatique
│   │
│   └── data/
│       ├── embeddings.json   # Cache local des visages
│       └── offline.db        # Logs en attente
│
└── docs/
    ├── SETUP_CLOUD.md
    ├── SETUP_AGENT.md
    └── API_DOCUMENTATION.md
```

---

## 🏢 PARTIE 1 : PORTAIL CLOUD

### Modèles de Données

**Company (Multi-tenant)**
- `name`: Nom de l'entreprise
- `api_key`: Clé unique pour authentification agent
- `subscription_status`: FREE, PREMIUM, ENTERPRISE
- `max_employees`: Limite selon abonnement
- `created_at`, `updated_at`

**Employee**
- `company`: ForeignKey → Company
- `employee_id`: Matricule unique
- `full_name`: Nom complet
- `photo`: Image de référence
- `face_embedding`: JSON (vecteur 128D)
- `is_active`: Booléen
- `created_at`

**Attendance**
- `employee`: ForeignKey → Employee
- `timestamp`: DateTime du pointage
- `type`: ENTRÉE / SORTIE
- `status`: NORMAL, RETARD, AVANCE
- `confidence`: Score de reconnaissance
- `source`: LOCAL_AGENT, WEB, MOBILE
- `synced_at`: NULL si enregistré localement d'abord

### API Endpoints (Django REST Framework)

**1. GET /api/v1/sync/employees/**
```json
Headers: {"Authorization": "ApiKey YOUR_API_KEY"}
Response: {
  "employees": [
    {
      "id": 1,
      "employee_id": "EMP001",
      "full_name": "John Doe",
      "face_embedding": [0.123, -0.456, ...],
      "photo_url": "https://cloud.com/media/faces/1.jpg"
    }
  ],
  "last_sync": "2025-12-23T10:30:00Z"
}
```

**2. POST /api/v1/log/attendance/**
```json
Headers: {"Authorization": "ApiKey YOUR_API_KEY"}
Body: {
  "employee_id": "EMP001",
  "timestamp": "2025-12-23T08:15:30",
  "type": "ENTRÉE",
  "confidence": 0.87,
  "offline_id": "local-uuid-123"  // Pour déduplication
}
Response: {"success": true, "attendance_id": 456}
```

**3. POST /api/v1/sync/batch/**
```json
// Envoi batch après reconnexion
Body: {
  "attendances": [
    {...}, {...}, {...}
  ]
}
```

---

## 💻 PARTIE 2 : AGENT LOCAL

### Configuration (settings.json)

```json
{
  "company": {
    "api_key": "your-cloud-api-key-here",
    "cloud_url": "https://visiontrack-cloud.com"
  },
  "camera": {
    "source_type": "webcam",  // "webcam" ou "ip"
    "webcam_index": 0,
    "ip_url": "rtsp://admin:password@192.168.1.100:554/stream",
    "fallback_webcam": true
  },
  "recognition": {
    "confidence_threshold": 0.75,
    "cooldown_minutes": 5,
    "frame_skip": 3
  },
  "sync": {
    "check_interval_seconds": 30,
    "retry_attempts": 3,
    "offline_mode_enabled": true
  }
}
```

### Architecture de l'Agent

**1. CameraStream (vision/camera_stream.py)**
```python
class CameraStream:
    def __init__(self, config):
        self.source_type = config['source_type']
        self.webcam_index = config.get('webcam_index', 0)
        self.ip_url = config.get('ip_url')
        
    def connect(self):
        """Tente connexion IP, fallback sur webcam"""
        
    def read_frame(self):
        """Retourne frame ou None"""
        
    def is_alive(self):
        """Vérifie si le flux est actif"""
```

**2. FaceEngine (vision/face_engine.py)**
```python
class FaceRecognitionEngine:
    def __init__(self, embeddings_db):
        self.embeddings = embeddings_db
        self.detector = cv2.CascadeClassifier(...)
        
    def detect_and_identify(self, frame):
        """
        Returns: List[{
            'employee_id': str,
            'confidence': float,
            'bbox': tuple
        }]
        """
```

**3. CloudAPI (sync/cloud_api.py)**
```python
class CloudAPI:
    def __init__(self, api_key, base_url):
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'ApiKey {api_key}'
        })
        
    def fetch_employees(self):
        """Download embeddings from cloud"""
        
    def log_attendance(self, data):
        """Send attendance to cloud"""
        
    def is_online(self):
        """Quick health check"""
```

**4. OfflineQueue (sync/offline_queue.py)**
```python
class OfflineQueue:
    def __init__(self, db_path='data/offline.db'):
        self.conn = sqlite3.connect(db_path)
        
    def push(self, attendance_data):
        """Store attendance locally"""
        
    def pop_all(self):
        """Get all pending attendances"""
        
    def mark_synced(self, ids):
        """Delete synced records"""
```

---

## 🎨 Dashboard Design (Tailwind + DaisyUI)

**Palette de Couleurs**
- Primary: `#1E3A8A` (Bleu nuit)
- Secondary: `#64748B` (Gris ardoise)
- Success: `#10B981` (Vert)
- Warning: `#F59E0B` (Orange)
- Background: `#F9FAFB` (Gris clair)

**Composants Clés**
1. **Header**: Logo + Nom entreprise + Statut abonnement
2. **Stats Cards**: Présents aujourd'hui, Retards, Total employés
3. **Timeline Live**: Flux en temps réel des pointages
4. **Employees Grid**: Photos + Statut (Présent/Absent)
5. **Filters**: Date, Type, Employé

---

## 🔒 Sécurité

1. **API Key Rotation**: Possibilité de regénérer la clé
2. **Rate Limiting**: 100 req/min par company
3. **HTTPS Only**: Toutes les communications chiffrées
4. **Photo Privacy**: URLs signées temporaires
5. **GDPR Compliant**: Suppression des données possible

---

## 🚀 Workflow Complet

```mermaid
sequenceDiagram
    Agent->>Cloud: GET /api/sync/employees/
    Cloud-->>Agent: [Embeddings JSON]
    Agent->>Caméra: Démarrer capture
    Caméra-->>Agent: Frames vidéo
    Agent->>Agent: Détecter visage
    Agent->>Agent: Comparer embeddings
    Agent->>Cloud: POST /api/log/attendance/
    alt Cloud accessible
        Cloud-->>Agent: 201 Created
    else Hors ligne
        Agent->>SQLite: Stocker localement
        Agent->>Cloud: Retry toutes les 30s
    end
```

---

## 📊 Avantages de l'Architecture

✅ **Scalabilité**: Multi-tenant pour des milliers d'entreprises  
✅ **Résilience**: Fonctionne offline, sync auto  
✅ **Flexibilité**: Webcam OU caméra IP (Tapo C200)  
✅ **Performance**: Cache local des embeddings  
✅ **Maintenance**: Agent autonome, updates côté cloud  
✅ **Coûts**: 1 cloud + N agents gratuits  

---

## 🔧 Technologies

**Cloud**: Django 5, DRF, PostgreSQL, Tailwind, DaisyUI, Celery (tasks async)  
**Agent**: Python 3.10+, OpenCV, DeepFace, requests, sqlite3  
**Déploiement**: Cloud (Heroku/Render), Agent (Exe Windows/Mac/Linux)
