# 📚 Documentation API VisionTrack v2

**Version**: 2.0 (avec type automatique ENTRÉE/SORTIE)  
**Base URL**: `https://votre-domaine.com/api/v1/`  
**Authentification**: API Key (Header: `X-API-Key`)

---

## 🔐 Authentification

Toutes les requêtes API nécessitent une clé API valide dans le header HTTP :

```http
X-API-Key: 
```

### Obtenir une Clé API

1. Créer un compte sur le portail Cloud
2. Dashboard > Paramètres > Clé API
3. Copier et stocker la clé en sécurité

---

## 📋 Endpoints

### 1. Health Check

Vérifie que l'API est accessible.

**Endpoint**: `GET /api/v1/health/`  
**Authentification**: ❌ Non requise  

**Response 200**:
```json
{
  "status": "ok",
  "timestamp": "2025-12-27T10:30:00Z"
}
```

---

### 2. Synchronisation Employés

Télécharge la liste des employés actifs avec leurs embeddings faciaux.

**Endpoint**: `GET /api/v1/sync/employees/`  
**Authentification**: ✅ API Key requise  

**Response 200**:
```json
{
  "success": true,
  "company": {
    "id": "uuid",
    "name": "Ma Société"
  },
  "employees": [
    {
      "employee_id": "EMP001",
      "full_name": "Jean Dupont",
      "email": "jean.dupont@example.com",
      "photo_url": "https://domain.com/media/employees/photos/jean.jpg",
      "face_embedding": [0.123, -0.456, ...],  // 128 dimensions
      "is_active": true
    }
  ],
  "total": 25,
  "last_sync": "2025-12-27T10:30:00Z"
}
```

---

### 3. ⭐ Enregistrer un Pointage (AUTO TYPE)

**NOUVEAU**: Enregistre un pointage avec **détermination automatique du type** (ENTRÉE/SORTIE).

**Endpoint**: `POST /api/v1/log/attendance/`  
**Authentification**: ✅ API Key requise  

**Request Body**:
```json
{
  "employee_id": "EMP001",
  "timestamp": "2025-12-27T08:15:30Z",
  "type": "ENTRÉE",  // ⚠️ OPTIONNEL - Auto-déterminé si absent
  "confidence": 0.87,
  "offline_id": "device123_abc12345"  // UUID local pour déduplication
}
```

**💡 Logique Automatique du Type**:

Si le champ `type` est **omis** ou **vide**, le serveur détermine automatiquement selon cette logique :

| Situation | Type Déterminé |
|-----------|----------------|
| Aucun pointage aujourd'hui | **ENTRÉE** |
| Dernier pointage = ENTRÉE | **SORTIE** |
| Dernier pointage = SORTIE | **ENTRÉE** |
| Dernier pointage > 12 heures | **ENTRÉE** (nouvelle journée) |

**Response 201**:
```json
{
  "success": true,
  "attendance_id": "uuid",
  "employee": "Jean Dupont",
  "type": "SORTIE",  // Type final (auto-déterminé ou fourni)
  "timestamp": "2025-12-27T08:15:30Z",
  "message": "Pointage enregistré pour Jean Dupont"
}
```

**Response 400** (Erreur):
```json
{
  "success": false,
  "errors": {
    "employee_id": ["Cet employé n'existe pas"],
    "confidence": ["Doit être entre 0 et 1"]
  }
}
```

---

### 4. ⭐ Obtenir le Prochain Type de Pointage (NOUVEAU)

Détermine le prochain type de pointage attendu pour un employé donné.

**Endpoint**: `GET /api/v1/attendance/next-type/`  
**Authentification**: ✅ API Key requise  

**Query Parameters**:
- `employee_id` (requis): Matricule de l'employé

**Exemple**:
```http
GET /api/v1/attendance/next-type/?employee_id=EMP001
```

**Response 200** (Employé avec pointages):
```json
{
  "success": true,
  "employee_id": "EMP001",
  "employee_name": "Jean Dupont",
  "next_type": "SORTIE",
  "last_attendance": {
    "type": "ENTRÉE",
    "timestamp": "2025-12-27T08:15:30Z"
  }
}
```

**Response 200** (Aucun pointage):
```json
{
  "success": true,
  "employee_id": "EMP002",
  "employee_name": "Marie Martin",
  "next_type": "ENTRÉE",
  "last_attendance": null
}
```

**Response 404**:
```json
{
  "success": false,
  "message": "Employé EMP999 introuvable"
}
```

**💡 Cas d'Usage**:
- Afficher à l'agent local le type attendu avant envoi
- Validation côté client de la séquence ENTRÉE/SORTIE
- Interface UI pour indiquer à l'utilisateur quelle action est attendue

---

### 5. Synchronisation Batch

Synchronise plusieurs pointages en une seule requête (mode offline).

**Endpoint**: `POST /api/v1/sync/batch/`  
**Authentification**: ✅ API Key requise  

**Request Body**:
```json
{
  "attendances": [
    {
      "employee_id": "EMP001",
      "timestamp": "2025-12-27T08:15:30Z",
      "type": "ENTRÉE",  // Optionnel ici aussi
      "confidence": 0.87,
      "offline_id": "device123_abc12345"
    },
    {
      "employee_id": "EMP002",
      "timestamp": "2025-12-27T08:20:15Z",
      "confidence": 0.92,
      "offline_id": "device123_def67890"
      // Pas de "type" → auto-déterminé
    }
  ]
}
```

**Response 201**:
```json
{
  "success": true,
  "created": 2,
  "errors": [],
  "message": "2 pointages synchronisés"
}
```

**Response 201** (Avec erreurs partielles):
```json
{
  "success": true,
  "created": 1,
  "errors": [
    {
      "offline_id": "device123_def67890",
      "error": "Employé introuvable"
    }
  ],
  "message": "1 pointages synchronisés"
}
```

---

### 6. Enregistrer un Agent Local

Enregistre ou met à jour un appareil agent local.

**Endpoint**: `POST /api/v1/agent/register/`  
**Authentification**: ✅ API Key requise  

**Request Body**:
```json
{
  "device_name": "Raspberry Pi - Entrée Principale",
  "device_id": "rpi-001-abc123",
  "ip_address": "192.168.1.50",
  "camera_type": "IP"  // "WEBCAM" | "IP"
}
```

**Response 201**:
```json
{
  "success": true,
  "agent": {
    "id": "uuid",
    "device_name": "Raspberry Pi - Entrée Principale",
    "device_id": "rpi-001-abc123",
    "ip_address": "192.168.1.50",
    "camera_type": "IP",
    "is_active": true,
    "last_seen": "2025-12-27T10:30:00Z",
    "created_at": "2025-12-27T10:30:00Z"
  },
  "message": "Agent enregistré avec succès"
}
```

---

### 7. Heartbeat Agent

Envoie un signal de vie de l'agent au serveur (toutes les 5 minutes recommandé).

**Endpoint**: `POST /api/v1/agent/heartbeat/`  
**Authentification**: ✅ API Key requise  

**Request Body**:
```json
{
  "device_id": "rpi-001-abc123",
  "status": "online",
  "camera_connected": true
}
```

**Response 200**:
```json
{
  "success": true,
  "message": "Heartbeat reçu",
  "server_time": "2025-12-27T10:30:00Z"
}
```

**Response 404**:
```json
{
  "success": false,
  "message": "Agent non enregistré. Appelez /api/agent/register/ d'abord"
}
```

---

### 8. Informations Entreprise

Récupère les informations de l'entreprise authentifiée.

**Endpoint**: `GET /api/v1/company/info/`  
**Authentification**: ✅ API Key requise  

**Response 200**:
```json
{
  "success": true,
  "company": {
    "id": "uuid",
    "name": "Ma Société SARL",
    "subscription": "PREMIUM",
    "max_employees": 100,
    "employee_count": 45,
    "is_active": true,
    "created_at": "2025-01-15T10:00:00Z"
  }
}
```

---

## 🚨 Codes d'Erreur

| Code | Signification |
|------|--------------|
| 200 | Succès (GET) |
| 201 | Créé avec succès (POST) |
| 400 | Requête invalide (données manquantes ou incorrectes) |
| 401 | Authentification manquante ou clé API invalide |
| 403 | Accès interdit (clé API désactivée) |
| 404 | Ressource introuvable (employé, agent, etc.) |
| 429 | Rate limit dépassé (100 req/min) |
| 500 | Erreur serveur interne |

---

## 📊 Rate Limiting

- **Limite globale**: 100 requêtes par minute par clé API
- **Header de réponse**: `X-RateLimit-Remaining: 95`
- **Dépassement**: HTTP 429 avec message `{"message": "Rate limit exceeded. Retry after 60s"}`

**Recommandations**:
- Utiliser `/sync/batch/` pour regrouper les pointages offline
- Implémenter un backoff exponentiel sur les erreurs 429
- Mettre en cache la liste des employés localement (synchroniser toutes les 30 min)

---

## 🔄 Workflows

### Workflow 1: Démarrage Agent Local

```
1. Agent démarre
2. POST /api/v1/agent/register/ 
   → Enregistre l'appareil
3. GET /api/v1/sync/employees/
   → Télécharge employés + embeddings
4. Charger embeddings en mémoire
5. Démarrer caméra et reconnaissance faciale
6. Boucle: POST /api/v1/agent/heartbeat/ (toutes les 5 min)
```

### Workflow 2: Détection de Visage (TYPE AUTO)

```
1. Caméra capture une frame
2. Détection de visage (OpenCV Haar Cascade)
3. Extraction embedding (DeepFace Facenet 128D)
4. Comparaison avec embeddings locaux
5. Match trouvé? (distance < 0.7)
   ├─ OUI: Employé identifié
   │   ├─ GET /api/v1/attendance/next-type/?employee_id=EMP001
   │   │   → Réponse: {"next_type": "SORTIE"}
   │   ├─ POST /api/v1/log/attendance/
   │   │   Body: {employee_id, timestamp, confidence}
   │   │   (Pas de "type" → serveur utilise "SORTIE")
   │   └─ Afficher confirmation à l'utilisateur
   └─ NON: Ignorer ou alerter "Visage inconnu"
```

### Workflow 3: Mode Offline → Resynchronisation

```
1. Agent détecte perte de connexion
2. Basculer en mode OFFLINE
3. Stocker pointages localement dans queue
   [
     {employee_id, timestamp, type: "ENTRÉE", confidence, offline_id},
     {employee_id, timestamp, type: "SORTIE", confidence, offline_id}
   ]
4. Polling toutes les 30s: Tentative connexion cloud
5. Connexion restaurée?
   ├─ OUI:
   │   ├─ POST /api/v1/sync/batch/
   │   │   Body: {attendances: [tous les pointages]}
   │   ├─ Réponse: {created: 5, errors: []}
   │   └─ Vider la queue locale
   └─ NON: Continuer en mode offline
```

### Workflow 4: Séquence ENTRÉE/SORTIE

```
Exemple sur une journée:

08:15 → Employé détecté
        GET /next-type/ → "ENTRÉE"
        POST /log/attendance/ → Enregistré "ENTRÉE"

12:00 → Employé détecté
        GET /next-type/ → "SORTIE"
        POST /log/attendance/ → Enregistré "SORTIE"

13:30 → Employé détecté
        GET /next-type/ → "ENTRÉE"
        POST /log/attendance/ → Enregistré "ENTRÉE"

17:45 → Employé détecté
        GET /next-type/ → "SORTIE"
        POST /log/attendance/ → Enregistré "SORTIE"

Jour suivant 08:10 → Employé détecté
                    GET /next-type/ → "ENTRÉE" (> 12h depuis dernier)
```

---

## 💡 Bonnes Pratiques

### 1. ⭐ Utiliser le Type Automatique (Recommandé)

```python
# ✅ RECOMMANDÉ: Laisser le serveur décider
attendance_data = {
    "employee_id": "EMP001",
    "timestamp": datetime.now().isoformat(),
    "confidence": 0.87,
    "offline_id": f"{device_id}_{uuid.uuid4().hex[:8]}"
    # Pas de "type" → Le serveur détermine automatiquement
}

response = cloud_api.log_attendance(attendance_data, auto_type=True)

# Le serveur a déterminé le type selon la logique ENTRÉE/SORTIE
print(response["type"])  # → "SORTIE"
```

### 2. Pré-vérification du Type (Optionnel)

```python
# ⚠️ OPTIONNEL: Afficher le type attendu à l'utilisateur
next_type = cloud_api.get_next_attendance_type("EMP001")
print(f"Prochain pointage attendu: {next_type}")

# Puis envoyer sans "type" (le serveur redéterminera)
attendance_data = {
    "employee_id": "EMP001",
    "timestamp": datetime.now().isoformat(),
    "confidence": 0.87,
}

cloud_api.log_attendance(attendance_data)
```

### 3. Type Manuel (Cas Spécifiques)

```python
# ❌ À ÉVITER: Type fixe (ne respecte pas la séquence)
attendance_data["type"] = "ENTRÉE"  # Toujours ENTRÉE = incohérent

# ✅ OK POUR: Correction manuelle ou import de données
attendance_data["type"] = "SORTIE"  # Si vous savez que c'est une sortie
```

### 4. Gestion de la Clé API

```python
# ✅ Bon: Fichier de configuration
import json
with open('settings.json') as f:
    config = json.load(f)
    api_key = config['company']['api_key']

# ✅ Bon: Variables d'environnement
import os
api_key = os.getenv('VISIONTRACK_API_KEY')

# ❌ Mauvais: Hardcoder dans le code
api_key = "VT_abc123..."  # JAMAIS !
```

### 5. Gestion des Erreurs et Retry

```python
import requests
import time

def log_attendance_with_retry(attendance_data, max_retries=3):
    """Envoie un pointage avec retry automatique"""
    
    for attempt in range(max_retries):
        try:
            response = requests.post(
                f'{cloud_url}/api/v1/log/attendance/',
                headers={'X-API-Key': api_key},
                json=attendance_data,
                timeout=10
            )
            
            # Succès
            if response.status_code == 201:
                return response.json()
            
            # Rate limit → attendre
            if response.status_code == 429:
                time.sleep(60)
                continue
            
            # Autre erreur
            response.raise_for_status()
            
        except requests.exceptions.Timeout:
            logger.warning(f"Timeout (tentative {attempt+1}/{max_retries})")
            time.sleep(2 ** attempt)  # Backoff exponentiel: 1s, 2s, 4s
            
        except Exception as e:
            logger.error(f"Erreur: {e}")
            break
    
    # Échec → Mode offline
    offline_queue.push(attendance_data)
    return None
```

### 6. Offline_ID pour Déduplication

```python
import uuid

device_id = "rpi-001"  # ID unique de l'appareil

# Générer un ID unique par pointage
attendance_data = {
    "employee_id": "EMP001",
    "timestamp": datetime.now().isoformat(),
    "confidence": 0.87,
    "offline_id": f"{device_id}_{uuid.uuid4().hex[:8]}"
    # Ex: "rpi-001_a3f5b2c1"
}

# Si le même pointage est envoyé plusieurs fois (retry, resync),
# le serveur ignore les doublons grâce à l'offline_id
```

---

## 🧪 Tests avec cURL

### Test de connexion
```bash
curl -X GET "https://votre-domaine.com/api/v1/health/"
```

### Synchroniser employés
```bash
curl -X GET "https://votre-domaine.com/api/v1/sync/employees/" \
  -H "X-API-Key: "
```

### Obtenir le prochain type de pointage
```bash
curl -X GET "https://votre-domaine.com/api/v1/attendance/next-type/?employee_id=EMP001" \
  -H "X-API-Key: "
```

### Enregistrer un pointage (type automatique)
```bash
curl -X POST "https://votre-domaine.com/api/v1/log/attendance/" \
  -H "X-API-Key: " \
  -H "Content-Type: application/json" \
  -d '{
    "employee_id": "EMP001",
    "timestamp": "2025-12-27T08:15:30Z",
    "confidence": 0.87,
    "offline_id": "test_abc123"
  }'
```

### Enregistrer un pointage (type manuel)
```bash
curl -X POST "https://votre-domaine.com/api/v1/log/attendance/" \
  -H "X-API-Key: " \
  -H "Content-Type: application/json" \
  -d '{
    "employee_id": "EMP001",
    "timestamp": "2025-12-27T08:15:30Z",
    "type": "ENTRÉE",
    "confidence": 0.87,
    "offline_id": "test_abc123"
  }'
```

---

## 🎯 Exemples d'Intégration

### Python (Agent Local)

```python
from datetime import datetime
import uuid
from sync.cloud_api import CloudAPI

# Configuration
cloud_api = CloudAPI({
    'api_key': 'VT_xxxxx',
    'cloud_url': 'https://visiontrack.com',
    'timeout': 10
})

# Détection d'un employé
employee_id = "EMP001"
confidence = 0.87

# Méthode 1: Type automatique (RECOMMANDÉ)
attendance_data = {
    "employee_id": employee_id,
    "timestamp": datetime.now().isoformat(),
    "confidence": confidence,
    "offline_id": f"rpi001_{uuid.uuid4().hex[:8]}"
}

result = cloud_api.log_attendance(attendance_data, auto_type=True)
print(f"✅ Pointage enregistré: {result['type']}")

# Méthode 2: Pré-vérification du type
next_type = cloud_api.get_next_attendance_type(employee_id)
print(f"📊 Type attendu: {next_type}")

# Puis envoyer (avec ou sans type)
result = cloud_api.log_attendance(attendance_data)
```

### JavaScript (Interface Web)

```javascript
const API_KEY = 'VT_xxxxx';
const BASE_URL = 'https://visiontrack.com/api/v1';

// Fonction pour obtenir le prochain type
async function getNextType(employeeId) {
  const response = await fetch(
    `${BASE_URL}/attendance/next-type/?employee_id=${employeeId}`,
    {
      headers: {
        'X-API-Key': API_KEY
      }
    }
  );
  
  const data = await response.json();
  return data.next_type;  // "ENTRÉE" ou "SORTIE"
}

// Fonction pour enregistrer un pointage (type auto)
async function logAttendance(employeeId, confidence) {
  const response = await fetch(`${BASE_URL}/log/attendance/`, {
    method: 'POST',
    headers: {
      'X-API-Key': API_KEY,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      employee_id: employeeId,
      timestamp: new Date().toISOString(),
      confidence: confidence,
      offline_id: `web_${crypto.randomUUID().slice(0, 8)}`
      // Pas de "type" → auto-déterminé
    })
  });
  
  const data = await response.json();
  console.log(`✅ Pointage: ${data.type}`);
  return data;
}

// Utilisation
const nextType = await getNextType('EMP001');
console.log(`Prochain: ${nextType}`);  // Afficher à l'utilisateur

await logAttendance('EMP001', 0.87);
```

---

## 🔧 Migration v1 → v2

Si vous utilisez l'ancienne version avec type obligatoire :

### Avant (v1)
```python
# Type manuel fixe
attendance_data = {
    "employee_id": "EMP001",
    "timestamp": datetime.now().isoformat(),
    "type": "ENTRÉE",  # TOUJOURS obligatoire
    "confidence": 0.87
}
```

### Après (v2)
```python
# Type automatique
attendance_data = {
    "employee_id": "EMP001",
    "timestamp": datetime.now().isoformat(),
    # "type" OMIS → auto-déterminé par le serveur
    "confidence": 0.87,
    "offline_id": f"{device_id}_{uuid.uuid4().hex[:8]}"  # NOUVEAU: déduplication
}
```

**Compatibilité**: L'API v2 accepte toujours le champ `type` pour rétrocompatibilité, mais il devient optionnel.

---

## 📞 Support

- **Documentation complète**: https://visiontrack.com/docs
- **Email support**: support@visiontrack.com
- **GitHub Issues**: https://github.com/visiontrack/agent/issues
- **Forum communauté**: https://forum.visiontrack.com

---

## 📝 Changelog

### v2.0 (27/12/2025)
- ✨ **NOUVEAU**: Type de pointage automatique (ENTRÉE/SORTIE)
- ✨ **NOUVEAU**: Endpoint `/attendance/next-type/`
- ✨ Champ `type` optionnel dans `/log/attendance/`
- ✨ Logique intelligente basée sur le dernier pointage
- ✨ Support du champ `offline_id` pour déduplication
- 🐛 Correction de la validation de séquence

### v1.0 (15/12/2025)
- 🎉 Version initiale
- Synchronisation employés
- Enregistrement pointages
- Mode offline/batch
- Gestion agents
