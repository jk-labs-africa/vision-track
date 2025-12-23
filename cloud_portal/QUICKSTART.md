# GUIDE DE DÉMARRAGE RAPIDE - VisionTrack Cloud Portal

## 🚀 Installation et Configuration

### 1. Installation des dépendances

```bash
cd cloud_portal
pip install -r requirements.txt
```

### 2. Configuration de la base de données

Copiez `.env.example` vers `.env` et configurez vos variables :

```bash
cp .env.example .env
nano .env
```

Modifiez les valeurs selon votre configuration PostgreSQL (Aiven ou local).

### 3. Migrations de la base de données

```bash
python manage.py makemigrations companies
python manage.py migrate
```

### 4. Créer un superutilisateur

```bash
python manage.py createsuperuser
```

### 5. Créer votre première entreprise

1. Démarrez le serveur : `python manage.py runserver`
2. Allez sur http://localhost:8000/admin
3. Connectez-vous avec votre superutilisateur
4. Créez une nouvelle **Company** :
   - Nom de l'entreprise
   - Owner (votre compte)
   - Subscription Status: `active`
   - Max Employees: 100 (par exemple)
   - **Notez la clé API générée automatiquement**

### 6. Ajouter des employés

Dans l'admin, créez des **Employees** :
- Liez-les à votre entreprise
- Ajoutez leurs photos (pour génération des embeddings)
- Activez-les (`is_active = True`)

### 7. Configurer l'agent local

Copiez la clé API de votre entreprise dans `/local_agent/settings.json` :

```json
{
  "company": {
    "api_key": "VOTRE_CLE_API_ICI",
    "api_url": "http://localhost:8000/api/v1"
  }
}
```

### 8. Démarrer l'agent local

```bash
cd ../local_agent
pip install -r requirements.txt
python main.py
```

## 📋 Endpoints API Disponibles

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/api/v1/health/` | GET | Health check (sans auth) |
| `/api/v1/sync/employees/` | GET | Liste des employés |
| `/api/v1/attendance/log/` | POST | Enregistrer 1 pointage |
| `/api/v1/attendance/sync-batch/` | POST | Sync batch (max 1000) |
| `/api/v1/agent/register/` | POST | Enregistrer agent |
| `/api/v1/agent/heartbeat/` | POST | Signal de vie |
| `/api/v1/company/info/` | GET | Infos entreprise |

## 🔍 Test rapide

```bash
# Test health check (sans authentification)
curl http://localhost:8000/api/v1/health/

# Test avec votre API key
curl -H "X-API-Key: VOTRE_CLE_API" http://localhost:8000/api/v1/sync/employees/
```

## 📊 Dashboard

Accédez au dashboard sur http://localhost:8000

## ⚠️ Points importants

1. **API Key** : Chaque entreprise a une clé unique générée automatiquement
2. **Multi-tenant** : Isolation complète par entreprise
3. **Embeddings** : Générés automatiquement lors de l'upload de photos
4. **Offline** : L'agent stocke localement si cloud indisponible
5. **Déduplication** : Les pointages offline ont un `offline_id` unique

## 🐛 Dépannage

### Erreur de connexion DB
- Vérifiez vos credentials dans `.env`
- Pour Aiven : `DB_SSLMODE=require`

### Imports rest_framework non trouvés
- `pip install djangorestframework`

### L'agent ne se connecte pas
1. Vérifiez l'API key dans `local_agent/settings.json`
2. Testez avec `curl http://localhost:8000/api/v1/health/`
3. Consultez les logs dans `local_agent/logs/`

### Pas de reconnaissance faciale
1. Vérifiez que les employés ont des photos
2. Vérifiez `face_embedding` dans l'admin (doit être non null)
3. Consultez les logs de l'agent

## 📚 Documentation complète

- [ARCHITECTURE_CLOUD.md](../ARCHITECTURE_CLOUD.md) : Architecture détaillée
- [API_DOCUMENTATION.md](../API_DOCUMENTATION.md) : API complète
- [SETUP_AGENT.md](../SETUP_AGENT.md) : Configuration agent (30 pages)
