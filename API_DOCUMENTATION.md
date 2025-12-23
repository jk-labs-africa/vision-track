# 📚 Documentation API VisionTrack Cloud

**Base URL:** `https://visiontrack-cloud.com/api/v1/`

**Authentification:** API Key dans le header

```http
Authorization: ApiKey VT_your_api_key_here
```

---

## 🔐 Authentification

Toutes les requêtes nécessitent une **API Key** valide.

**Obtenir votre clé :**
1. Connectez-vous au portail cloud
2. Accédez à **Paramètres → API**
3. Copiez votre clé (format `VT_xxxxxxxxxxxxxx`)

**Sécurité :**
- Gardez votre clé secrète
- Régénérez-la si compromise
- Rate limit: 100 requêtes/minute

---

## 📡 Endpoints

### 1. Health Check

Teste la connexion au cloud.

**Endpoint:** `GET /health/`

**Headers:**
```http
Authorization: ApiKey VT_xxxxxx
```

**Réponse (200):**
```json
{
  "success": true,
  "status": "online",
  "company": "Ma Société",
  "server_time": "2025-12-23T10:30:00Z"
}
```

**Erreurs:**
- `401` : API Key invalide
- `403` : Compte désactivé

---

### 2. Synchroniser les Employés

Télécharge la liste des employés avec leurs embeddings.

**Endpoint:** `GET /sync/employees/`

**Headers:**
```http
Authorization: ApiKey VT_xxxxxx
```

**Réponse (200):**
```json
{
  "success": true,
  "company": {
    "id": "uuid-company",
    "name": "Ma Société"
  },
  "employees": [
    {
      "id": "uuid-emp-1",
      "employee_id": "EMP001",
      "full_name": "Jean Dupont",
      "face_embedding": [0.123, -0.456, 0.789, ...],  // 128 valeurs
      "photo_url": "https://cloud.com/media/employees/1.jpg",
      "is_active": true,
      "updated_at": "2025-12-20T08:00:00Z"
    },
    {
      "id": "uuid-emp-2",
      "employee_id": "EMP002",
      "full_name": "Marie Martin",
      "face_embedding": [...],
      "photo_url": "https://cloud.com/media/employees/2.jpg",
      "is_active": true,
      "updated_at": "2025-12-21T14:30:00Z"
    }
  ],
  "total": 2,
  "last_sync": "2025-12-23T10:30:00Z"
}
```

**Utilisation :**
- Appeler au démarrage de l'agent
- Recharger toutes les heures
- Stocker en cache localement

---

### 3. Enregistrer un Pointage

Envoie un pointage unique au cloud.

**Endpoint:** `POST /log/attendance/`

**Headers:**
```http
Authorization: ApiKey VT_xxxxxx
Content-Type: application/json
```

**Body:**
```json
{
  "employee_id": "EMP001",
  "timestamp": "2025-12-23T08:15:30",
  "type": "ENTRÉE",
  "confidence": 0.87,
  "offline_id": "local-uuid-123"
}
```

**Champs:**
- `employee_id` (requis): Matricule de l'employé
- `timestamp` (requis): ISO 8601 format
- `type` (requis): `"ENTRÉE"` ou `"SORTIE"`
- `confidence` (optionnel): 0.0 à 1.0
- `offline_id` (optionnel): UUID local pour déduplication

**Réponse (201):**
```json
{
  "success": true,
  "attendance_id": "uuid-attendance",
  "employee": "Jean Dupont",
  "timestamp": "2025-12-23T08:15:30",
  "message": "Pointage enregistré pour Jean Dupont"
}
```

**Erreurs:**
- `400` : Données invalides ou employé introuvable
- `409` : Pointage dupliqué (même `offline_id`)
- `429` : Rate limit dépassé

---

### 4. Synchroniser en Batch

Envoie plusieurs pointages d'un coup (mode offline).

**Endpoint:** `POST /sync/batch/`

**Headers:**
```http
Authorization: ApiKey VT_xxxxxx
Content-Type: application/json
```

**Body:**
```json
{
  "attendances": [
    {
      "employee_id": "EMP001",
      "timestamp": "2025-12-23T08:15:30",
      "type": "ENTRÉE",
      "confidence": 0.87,
      "offline_id": "local-uuid-1"
    },
    {
      "employee_id": "EMP002",
      "timestamp": "2025-12-23T08:20:45",
      "type": "ENTRÉE",
      "confidence": 0.92,
      "offline_id": "local-uuid-2"
    }
  ]
}
```

**Limites:**
- Max 1000 pointages par batch
- Timeout: 60 secondes

**Réponse (201):**
```json
{
  "success": true,
  "created": 2,
  "errors": [],
  "message": "2 pointages synchronisés"
}
```

**Réponse avec erreurs (201):**
```json
{
  "success": true,
  "created": 1,
  "errors": [
    {
      "data": {"employee_id": "EMP999", ...},
      "error": "Employee with ID EMP999 not found"
    }
  ],
  "message": "1 pointages synchronisés"
}
```

---

### 5. Enregistrer un Agent

Enregistre ou met à jour un agent local.

**Endpoint:** `POST /agent/register/`

**Headers:**
```http
Authorization: ApiKey VT_xxxxxx
Content-Type: application/json
```

**Body:**
```json
{
  "device_name": "PC-Reception",
  "device_id": "uuid-device",
  "ip_address": "192.168.1.50",
  "camera_type": "IP"
}
```

**Champs:**
- `device_name` (requis): Nom de l'appareil
- `device_id` (requis): UUID unique de l'agent
- `ip_address` (optionnel): Adresse IP
- `camera_type` (optionnel): `"WEBCAM"` ou `"IP"`

**Réponse (201 si nouveau, 200 si existant):**
```json
{
  "success": true,
  "agent": {
    "id": "uuid-agent",
    "device_name": "PC-Reception",
    "device_id": "uuid-device",
    "camera_type": "IP",
    "is_active": true,
    "last_seen": "2025-12-23T10:30:00Z",
    "registered_at": "2025-12-20T09:00:00Z"
  },
  "created": true,
  "message": "Agent enregistré"
}
```

---

### 6. Heartbeat

Signale que l'agent est toujours actif.

**Endpoint:** `POST /agent/heartbeat/`

**Headers:**
```http
Authorization: ApiKey VT_xxxxxx
Content-Type: application/json
```

**Body:**
```json
{
  "device_id": "uuid-device",
  "status": {
    "pending_sync": 5,
    "last_sync": "2025-12-23T10:25:00Z"
  }
}
```

**Réponse (200):**
```json
{
  "success": true,
  "message": "Heartbeat reçu",
  "server_time": "2025-12-23T10:30:00Z"
}
```

**Fréquence recommandée:** Toutes les 5 minutes

---

### 7. Informations Entreprise

Récupère les infos de l'entreprise.

**Endpoint:** `GET /company/info/`

**Headers:**
```http
Authorization: ApiKey VT_xxxxxx
```

**Réponse (200):**
```json
{
  "success": true,
  "company": {
    "id": "uuid-company",
    "name": "Ma Société",
    "subscription_status": "PREMIUM",
    "max_employees": 100,
    "employee_count": 45,
    "can_add_employee": true,
    "is_active": true
  }
}
```

---

## 🔄 Workflow Typique

### Démarrage de l'Agent

```python
import requests

headers = {
    'Authorization': 'ApiKey VT_xxxxxx',
    'Content-Type': 'application/json'
}

base_url = 'https://visiontrack-cloud.com/api/v1'

# 1. Health check
r = requests.get(f'{base_url}/health/', headers=headers)
print(r.json())

# 2. Enregistrer l'agent
r = requests.post(f'{base_url}/agent/register/', headers=headers, json={
    'device_name': 'PC-Reception',
    'device_id': 'my-uuid',
    'camera_type': 'WEBCAM'
})
print(r.json())

# 3. Télécharger les employés
r = requests.get(f'{base_url}/sync/employees/', headers=headers)
employees = r.json()['employees']
print(f"{len(employees)} employés chargés")
```

### Mode Online

```python
# Envoyer un pointage immédiatement
r = requests.post(f'{base_url}/log/attendance/', headers=headers, json={
    'employee_id': 'EMP001',
    'timestamp': '2025-12-23T08:15:30',
    'type': 'ENTRÉE',
    'confidence': 0.87
})
print(r.json())
```

### Mode Offline → Online

```python
# Synchroniser les pointages en attente
r = requests.post(f'{base_url}/sync/batch/', headers=headers, json={
    'attendances': [
        {'employee_id': 'EMP001', 'timestamp': '...', 'type': 'ENTRÉE', 'offline_id': 'uuid-1'},
        {'employee_id': 'EMP002', 'timestamp': '...', 'type': 'ENTRÉE', 'offline_id': 'uuid-2'}
    ]
})
print(f"{r.json()['created']} pointages synchronisés")
```

---

## ⚠️ Gestion des Erreurs

### Codes HTTP

- `200` : OK
- `201` : Créé
- `400` : Requête invalide
- `401` : Non authentifié (API Key manquante/invalide)
- `403` : Accès refusé (compte désactivé)
- `404` : Ressource introuvable
- `409` : Conflit (doublon)
- `429` : Rate limit dépassé
- `500` : Erreur serveur

### Retry Strategy

```python
import time

def api_call_with_retry(func, max_attempts=3):
    for attempt in range(1, max_attempts + 1):
        try:
            response = func()
            if response.status_code < 500:
                return response
        except Exception as e:
            print(f"Tentative {attempt} échouée: {e}")
        
        if attempt < max_attempts:
            time.sleep(2 ** attempt)  # Backoff exponentiel
    
    return None
```

---

## 📊 Rate Limiting

**Limites par API Key :**
- **100 requêtes/minute** pour les endpoints normaux
- **10 requêtes/minute** pour `/sync/batch/`
- **Unlimited** pour `/health/` et `/agent/heartbeat/`

**Headers de réponse :**
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1703329200
```

**Si dépassé (429) :**
```json
{
  "detail": "Request was throttled. Expected available in 45 seconds."
}
```

---

## 🔒 Sécurité

### HTTPS Obligatoire

Toutes les requêtes DOIVENT utiliser HTTPS.

### API Key Storage

**❌ Mauvais :**
```python
api_key = "VT_xxxxxx"  # Hardcodé dans le code
```

**✅ Bon :**
```python
import os
api_key = os.getenv('VISIONTRACK_API_KEY')  # Variable d'environnement
```

### Validation SSL

```python
# Production
response = requests.get(url, headers=headers, verify=True)

# Dev uniquement (avec certificat self-signed)
response = requests.get(url, headers=headers, verify=False)
```

---

## 🧪 Tester l'API

### Avec cURL

```bash
curl -X GET "https://visiontrack-cloud.com/api/v1/health/" \
  -H "Authorization: ApiKey VT_xxxxxx"
```

### Avec Postman

1. Importer la collection (lien)
2. Configurer l'API Key dans les variables
3. Tester chaque endpoint

### Avec Python

Voir exemples de code ci-dessus.

---

## 📞 Support

**Erreurs API :** Consultez les logs dans le dashboard cloud

**Problèmes de connexion :** Vérifiez `https://status.visiontrack.com`

**Questions :** support@visiontrack.com
