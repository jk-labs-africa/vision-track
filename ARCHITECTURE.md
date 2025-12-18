# 📐 Architecture Technique VisionTrack

## Vue d'ensemble

```
┌─────────────────────────────────────────────────────────────────┐
│                        VISIONTRACK SYSTEM                        │
└─────────────────────────────────────────────────────────────────┘

┌──────────────────┐       ┌──────────────────┐       ┌──────────────────┐
│   FRONTEND UI    │──────▶│   DJANGO VIEWS   │──────▶│  BUSINESS LOGIC  │
│  (HTML/Tailwind) │       │   (views.py)     │       │   (services.py)  │
└──────────────────┘       └──────────────────┘       └──────────────────┘
                                    │                           │
                                    ▼                           ▼
                           ┌──────────────────┐       ┌──────────────────┐
                           │   VISION ENGINE  │       │    POSTGRESQL    │
                           │   (engine.py)    │       │   + pgvector     │
                           └──────────────────┘       └──────────────────┘
                                    │
                                    ▼
                           ┌──────────────────┐
                           │  OPENCV/DEEPFACE │
                           │   (Face AI)      │
                           └──────────────────┘
```

## Stack technique détaillée

### Backend (Django 5.0+)
```
visiontrack/
├── settings.py         → Configuration globale
├── urls.py            → Routage principal
└── wsgi.py            → Point d'entrée WSGI

core/
├── models.py          → Modèles de données (ORM)
│   ├── Employee       → Employés avec embeddings
│   ├── Schedule       → Emplois du temps
│   ├── Attendance     → Pointages
│   └── AttendanceReport → Rapports
│
├── views.py           → Contrôleurs et APIs
│   ├── dashboard()    → Statistiques temps réel
│   ├── employees_*()  → CRUD employés
│   ├── attendances_*()→ Gestion pointages
│   └── api_*()        → Endpoints JSON
│
├── services.py        → Logique métier
│   ├── FaceEmbeddingService → Calcul embeddings
│   └── AttendanceService    → Gestion pointages
│
└── admin.py           → Interface admin Django
```

### Moteur de Vision
```
vision/
└── engine.py
    ├── FaceRecognitionEngine
    │   ├── extract_face_embedding()  → DeepFace
    │   ├── identify_face()           → Comparaison vectorielle
    │   ├── process_frame()           → Traitement temps réel
    │   └── start_camera_stream()     → Threading
    │
    └── get_engine_instance()         → Singleton
```

### Base de données PostgreSQL
```sql
-- Schéma simplifié

TABLE core_employee (
    id SERIAL PRIMARY KEY,
    employee_id VARCHAR(50) UNIQUE,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    email VARCHAR UNIQUE,
    phone VARCHAR(20),
    photo_reference ImageField,
    face_embedding JSONB,          -- Vecteur 128D
    is_active BOOLEAN,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

TABLE core_schedule (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER REFERENCES core_employee,
    day_of_week INTEGER,           -- 0-6
    start_time TIME,
    end_time TIME,
    tolerance_minutes INTEGER,
    is_active BOOLEAN,
    UNIQUE(employee_id, day_of_week, start_time)
);

TABLE core_attendance (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER REFERENCES core_employee,
    timestamp TIMESTAMP,
    attendance_type VARCHAR(10),   -- ENTRÉE/SORTIE
    status VARCHAR(20),            -- À L'HEURE/RETARD/AVANCE
    confidence FLOAT,              -- 0-1
    captured_image ImageField,
    notes TEXT,
    INDEX (timestamp),
    INDEX (employee_id, timestamp)
);
```

## Flux de données

### 1. Ajout d'un employé
```
┌────────────┐
│   Upload   │
│   Photo    │
└─────┬──────┘
      │
      ▼
┌────────────────────────────────────────────┐
│  views.employee_create()                   │
│  1. Valider le formulaire                  │
│  2. Sauvegarder Employee                   │
│  3. Extraire embedding (DeepFace)          │
│  4. Stocker embedding en JSONB             │
└────────────────────────────────────────────┘
      │
      ▼
┌────────────────────────────────────────────┐
│  FaceEmbeddingService.generate_embedding() │
│  1. DeepFace.represent()                   │
│  2. Modèle: Facenet (128D)                 │
│  3. Détecteur: OpenCV                      │
│  4. Retour: numpy.array                    │
└────────────────────────────────────────────┘
      │
      ▼
┌────────────────────────────────────────────┐
│  Employee.set_embedding_vector()           │
│  1. Convertir numpy → list                 │
│  2. Sauvegarder en JSONB                   │
└────────────────────────────────────────────┘
```

### 2. Reconnaissance en temps réel
```
┌──────────────┐
│  Démarrer    │
│  Caméra      │
└──────┬───────┘
       │
       ▼
┌─────────────────────────────────────────────────┐
│  FaceRecognitionEngine.start_camera_stream()    │
│  Thread séparé pour ne pas bloquer Django       │
└─────────────────────────────────────────────────┘
       │
       ▼ (Boucle infinie)
┌─────────────────────────────────────────────────┐
│  cv2.VideoCapture.read()                        │
│  → Récupérer une frame                          │
└─────────────────────────────────────────────────┘
       │
       ▼ (1 frame sur FRAME_SKIP)
┌─────────────────────────────────────────────────┐
│  FaceDetector.findFaces()                       │
│  → Détecter les visages (cvzone)                │
└─────────────────────────────────────────────────┘
       │
       ▼ (Pour chaque visage)
┌─────────────────────────────────────────────────┐
│  extract_face_embedding()                       │
│  → Générer embedding du visage détecté          │
└─────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────┐
│  identify_face()                                │
│  1. Comparer avec tous les employés actifs      │
│  2. Calculer distance cosinus                   │
│  3. Garder la meilleure correspondance          │
│  4. Vérifier seuil (THRESHOLD)                  │
└─────────────────────────────────────────────────┘
       │
       ▼ (Si match trouvé)
┌─────────────────────────────────────────────────┐
│  can_register_attendance()                      │
│  → Vérifier cooldown (5 min par défaut)         │
└─────────────────────────────────────────────────┘
       │
       ▼ (Si cooldown OK)
┌─────────────────────────────────────────────────┐
│  AttendanceService.register_attendance()        │
│  1. Récupérer Schedule du jour                  │
│  2. Calculer statut (À L'HEURE/RETARD)          │
│  3. Créer Attendance en DB                      │
│  4. Enregistrer timestamp dans cache cooldown   │
└─────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────┐
│  Callback vers l'UI                             │
│  → Mise à jour statistiques en temps réel       │
└─────────────────────────────────────────────────┘
```

### 3. Calcul de distance entre embeddings
```python
# Distance cosinus (par défaut)
def calculate_distance(emb1, emb2):
    # Normalisation
    dot_product = np.dot(emb1, emb2)
    norm_product = np.linalg.norm(emb1) * np.linalg.norm(emb2)
    
    # Similarité cosinus
    similarity = dot_product / norm_product
    
    # Distance = 1 - similarité
    distance = 1 - similarity
    
    return distance

# Si distance < THRESHOLD (0.4) → Match !
```

## Threading et performances

### Architecture multi-thread
```
┌──────────────────────────────────────────────────┐
│           THREAD PRINCIPAL (Django)              │
│  - Gestion requêtes HTTP                         │
│  - Rendu templates                               │
│  - APIs REST                                     │
└──────────────────────────────────────────────────┘
                      │
                      ├─────────────────────────────┐
                      ▼                             ▼
┌─────────────────────────────────┐   ┌─────────────────────────────────┐
│   THREAD CAMERA (Daemon)        │   │   THREAD PROCESSING             │
│  - Capture frames               │   │  - Traitement 1 frame sur N     │
│  - Détection visages            │   │  - Économie CPU                 │
│  - Mise à jour current_frame    │   │  - Asynchrone                   │
└─────────────────────────────────┘   └─────────────────────────────────┘
```

### Optimisations implémentées

1. **Frame Skipping** (FRAME_SKIP=10)
   - Traite seulement 1 frame sur 10
   - Réduit charge CPU de ~90%
   - Garde une réactivité acceptable

2. **Threading pour caméra**
   - Flux vidéo non-bloquant
   - Django reste responsive
   - Traitement en arrière-plan

3. **Cooldown système**
   - Cache en mémoire (defaultdict)
   - Évite doubles pointages
   - 5 minutes par défaut

4. **Singleton du moteur**
   - Une seule instance globale
   - Évite réinitialisation coûteuse
   - Thread-safe avec lock

5. **Indexation PostgreSQL**
   - Index sur timestamp
   - Index composite (employee, timestamp)
   - Requêtes optimisées

## Frontend - Interface utilisateur

### Tailwind CSS + DaisyUI
```
templates/
├── base.html              → Layout principal avec sidebar
│   ├── Sidebar navigation
│   ├── Mobile responsive
│   └── Theme: corporate
│
├── dashboard.html         → Statistiques temps réel
│   ├── Cards statistiques (présents, retards, etc.)
│   ├── Pointages récents (table)
│   ├── Employés présents (avatars)
│   └── Actions rapides (boutons)
│
├── employees/
│   ├── list.html         → Grille d'employés (cards)
│   ├── detail.html       → Profil détaillé + stats
│   └── create.html       → Formulaire avec upload
│
├── attendances/
│   └── list.html         → Table filtrable des pointages
│
├── camera/
│   └── view.html         → Flux vidéo temps réel
│       ├── <img> pour le stream MJPEG
│       ├── Statistiques live (FPS, détections)
│       └── Log d'activité
│
└── reports/
    └── list.html         → Liste des rapports générés
```

### JavaScript interactif
- Mise à jour temps réel (setInterval)
- Prévisualisation upload images
- Contrôles caméra (start/stop)
- Notifications visuelles
- Auto-refresh stats

## APIs REST

### Endpoints disponibles
```
POST /api/attendance/register/
  → Enregistrer un pointage manuel
  Body: {employee_id, type}

GET /api/statistics/
  → Récupérer statistiques du jour
  Response: {present_employees, late, on_time, ...}

GET /api/camera/start/?source=0
  → Démarrer reconnaissance faciale
  
GET /api/camera/stop/
  → Arrêter reconnaissance

GET /api/video-feed/
  → Stream MJPEG de la caméra
  Content-Type: multipart/x-mixed-replace
```

## Sécurité

### Mesures implémentées
- ✅ CSRF Protection (Django)
- ✅ Validation upload (types fichiers)
- ✅ Embeddings stockés côté serveur
- ✅ Pas d'exposition des embeddings en API
- ✅ Admin protégé par authentification
- ✅ Rate limiting (à configurer en prod)
- ✅ HTTPS recommandé en production

### À configurer en production
- [ ] SECRET_KEY unique
- [ ] DEBUG=False
- [ ] ALLOWED_HOSTS
- [ ] SSL/TLS
- [ ] Firewall (UFW)
- [ ] Backup automatique
- [ ] Monitoring (logs)

## Évolutivité

### Scalabilité horizontale
```
┌────────────────┐
│  Load Balancer │
│    (Nginx)     │
└────────┬───────┘
         │
         ├─────────┬─────────┬─────────┐
         ▼         ▼         ▼         ▼
    ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
    │ Django │ │ Django │ │ Django │ │ Django │
    │ Worker │ │ Worker │ │ Worker │ │ Worker │
    └────────┘ └────────┘ └────────┘ └────────┘
         │         │         │         │
         └─────────┴─────────┴─────────┘
                      │
                      ▼
              ┌──────────────┐
              │  PostgreSQL  │
              │  + pgvector  │
              └──────────────┘
```

### Améliorations futures possibles
1. **WebSocket** pour updates temps réel
2. **Redis** pour cache et session
3. **Celery** pour tâches asynchrones
4. **S3** pour stockage media
5. **GPU** pour accélération DeepFace
6. **Multi-caméras** simultanées
7. **API GraphQL** pour mobile
8. **Docker Swarm/Kubernetes** pour orchestration

---

**Architecture conçue pour être:**
- 🚀 Performante (threading, optimisations)
- 📈 Scalable (stateless, DB externe)
- 🔒 Sécurisée (Django best practices)
- 🛠️ Maintenable (code modulaire, commenté)
- 📱 Moderne (UI responsive, temps réel)
