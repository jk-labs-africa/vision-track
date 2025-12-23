# 🧪 GUIDE DE TEST LOCAL - VisionTrack

## ⚡ TESTS RAPIDES (15 minutes)

### ÉTAPE 1️⃣ : Installation Cloud Portal

```bash
# 1. Créer un environnement virtuel
cd ~/Documents/personal_projects/visiontrack/cloud_portal
python3 -m venv venv
source venv/bin/activate

# 2. Installer les dépendances
pip install --upgrade pip
pip install -r requirements.txt

# 3. Créer le fichier .env
cp .env.example .env
```

**Éditer `.env` avec tes credentials Aiven :**
```bash
nano .env
```

```env
SECRET_KEY=test-secret-key-123456789
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Ta base Aiven
DB_NAME=defaultdb
DB_USER=avnadmin
DB_PASSWORD=ton_password_aiven
DB_HOST=localhost
DB_PORT=24648
DB_SSLMODE=require
```

### ÉTAPE 2️⃣ : Migrations & Superuser

```bash
# 4. Appliquer les migrations
python manage.py makemigrations companies
python manage.py migrate

# 5. Créer un superutilisateur
python manage.py createsuperuser
# Username: admin
# Email: admin@visiontrack.com
# Password: admin123 (choisis un mot de passe)

# 6. Démarrer le serveur
python manage.py runserver
```

✅ **Test 1 :** Ouvre http://localhost:8000/admin
- Connecte-toi avec admin/admin123
- Tu dois voir l'interface Django admin

### ÉTAPE 3️⃣ : Créer une Entreprise (via Admin)

1. Va sur http://localhost:8000/admin/companies/company/
2. Clique "Ajouter Company"
3. Remplis :
   - **Name:** Mon Entreprise Test
   - **Owner:** admin
   - **Subscription status:** active
   - **Max employees:** 100
   - **Is active:** ✅
4. Clique "Enregistrer"
5. **📋 COPIE LA CLÉ API** (champ "Api key") → `vt_...`

### ÉTAPE 4️⃣ : Ajouter un Employé (toi-même pour tester)

1. Va sur http://localhost:8000/admin/companies/employee/
2. Clique "Ajouter Employee"
3. Remplis :
   - **Company:** Mon Entreprise Test
   - **Employee ID:** EMP001
   - **Full name:** Ton Nom
   - **Email:** ton@email.com
   - **Photo:** Upload une photo claire de ton visage (bien éclairée, face caméra)
   - **Is active:** ✅
4. Clique "Enregistrer"

### ÉTAPE 5️⃣ : Générer l'Embedding

```bash
# Dans le terminal où Django tourne, ouvre un shell
python manage.py shell
```

```python
from cloud_portal.companies.models import Employee

# Récupère ton employé
emp = Employee.objects.get(employee_id="EMP001")

# Génère l'embedding
emp.generate_embedding()

# Vérifie que c'est OK
print(f"Embedding généré : {emp.face_embedding is not None}")
print(f"Longueur : {len(emp.face_embedding) if emp.face_embedding else 0}")
# Doit afficher : Embedding généré : True, Longueur : 128

exit()
```

### ÉTAPE 6️⃣ : Tester l'API

```bash
# Ouvre un nouveau terminal (garde Django qui tourne)

# Test 1 : Health check (sans auth)
curl http://localhost:8000/api/v1/health/

# Réponse attendue :
# {"status":"ok","timestamp":"2025-12-23T...","version":"1.0.0"}

# Test 2 : Sync employees (avec ta clé API)
curl -H "X-API-Key: vt_TON_API_KEY_ICI" \
     http://localhost:8000/api/v1/sync/employees/

# Réponse attendue :
# {
#   "count": 1,
#   "employees": [
#     {
#       "id": "...",
#       "employee_id": "EMP001",
#       "full_name": "Ton Nom",
#       "face_embedding": [0.123, 0.456, ...]
#     }
#   ],
#   "last_sync": "..."
# }
```

✅ **Test 2 :** Si tu vois ton employé avec son embedding → API fonctionne !

### ÉTAPE 7️⃣ : Configuration Agent Local

```bash
# Nouveau terminal
cd ~/Documents/personal_projects/visiontrack/local_agent

# Créer un environnement virtuel séparé
python3 -m venv venv
source venv/bin/activate

# Installer les dépendances
pip install --upgrade pip
pip install -r requirements.txt

# Configurer settings.json
nano settings.json
```

**Éditer `settings.json` :**
```json
{
  "company": {
    "api_key": "vt_TON_API_KEY_ICI",
    "api_url": "http://localhost:8000/api/v1"
  },
  "camera": {
    "source_type": "webcam",
    "source_index": 0
  },
  "recognition": {
    "confidence_threshold": 0.75,
    "cooldown_minutes": 1
  },
  "sync": {
    "check_interval_seconds": 30,
    "heartbeat_interval_seconds": 300,
    "batch_size": 100
  },
  "agent": {
    "device_name": "MacBook Test",
    "log_level": "DEBUG"
  }
}
```

### ÉTAPE 8️⃣ : Lancer l'Agent (Reconnaissance Faciale)

```bash
# Toujours dans local_agent avec venv activé
python main.py
```

**Ce que tu dois voir :**
```
🚀 VisionTrack Agent Démarrage...
✓ Configuration chargée
✓ ID appareil: xxxxx
✓ Caméra connectée: webcam (index 0)
✓ 1 employés chargés en mémoire
✓ Agent enregistré auprès du cloud
✓ Synchronisation automatique démarrée

[Camera Feed] - Appuyez sur 'q' pour quitter
```

### ÉTAPE 9️⃣ : Test de Reconnaissance

1. **Une fenêtre OpenCV s'ouvre** avec le flux de ta webcam
2. **Place ton visage devant la caméra** (bien éclairé)
3. **Si ça te reconnaît :**
   ```
   ✓ Reconnaissance : Ton Nom (confiance: 0.92)
   ✓ Pointage envoyé au cloud
   ```
4. **Vérifie dans l'admin Django :**
   - Va sur http://localhost:8000/admin/companies/attendance/
   - Tu dois voir un nouveau pointage !

5. **Appuie sur 'q'** dans la fenêtre OpenCV pour arrêter

---

## 🐛 DÉPANNAGE

### Problème 1 : Erreur connexion PostgreSQL

```
django.db.utils.OperationalError: could not connect to server
```

**Solution :**
- Vérifie tes credentials dans `cloud_portal/.env`
- Teste la connexion :
```bash
psql "postgres://avnadmin:PASSWORD@localhost:24648/defaultdb?sslmode=require"
```

### Problème 2 : Pas de reconnaissance

**Causes possibles :**

1. **Pas d'embedding généré**
```python
python manage.py shell
>>> from cloud_portal.companies.models import Employee
>>> emp = Employee.objects.get(employee_id="EMP001")
>>> emp.generate_embedding()
```

2. **Photo de mauvaise qualité**
   - Re-prends une photo avec bon éclairage
   - Face caméra, sans lunettes de soleil
   - Upload à nouveau dans l'admin

3. **Seuil trop strict**
   - Dans `local_agent/settings.json`, change :
   ```json
   "confidence_threshold": 0.85
   ```

4. **Cooldown actif**
   - Attends 1 minute entre 2 tests
   - Ou change dans settings.json :
   ```json
   "cooldown_minutes": 0.1
   ```

### Problème 3 : Agent ne se connecte pas au cloud

```
✗ Erreur connexion API: Connection refused
```

**Solution :**
- Vérifie que Django tourne : http://localhost:8000/api/v1/health/
- Vérifie l'API key dans `local_agent/settings.json`
- Regarde les logs :
```bash
tail -f local_agent/logs/agent.log
```

### Problème 4 : Caméra ne s'ouvre pas

```
✗ Impossible de se connecter à la caméra
```

**Solution Mac :**
```bash
# Donne les permissions à Terminal
# Préférences Système → Sécurité → Confidentialité → Appareil photo
# ✅ Terminal

# Teste la caméra
python -c "import cv2; cap = cv2.VideoCapture(0); print('OK' if cap.isOpened() else 'FAIL')"
```

### Problème 5 : Import DeepFace échoue

```
ModuleNotFoundError: No module named 'deepface'
```

**Solution :**
```bash
# Réactive le venv
cd local_agent
source venv/bin/activate

# Réinstalle
pip install deepface tensorflow tf-keras
```

---

## 📊 VÉRIFICATIONS FINALES

### ✅ Checklist de Test Complet

- [ ] Django admin accessible (http://localhost:8000/admin)
- [ ] Entreprise créée avec API key
- [ ] Employé ajouté avec photo
- [ ] Embedding généré (128 dimensions)
- [ ] API health check répond
- [ ] API sync employees retourne l'employé
- [ ] Agent local se lance sans erreur
- [ ] Caméra s'ouvre
- [ ] Reconnaissance faciale fonctionne
- [ ] Pointage apparaît dans l'admin
- [ ] Dashboard affiche les stats (http://localhost:8000)

---

## 🎯 TESTS AVANCÉS

### Test Mode Offline

1. **Arrête Django** (Ctrl+C dans le terminal du serveur)
2. **Lance l'agent** : `python main.py`
3. **Place ton visage** devant la caméra
4. **Vérifie les logs :**
   ```
   ⚠ Cloud inaccessible - sauvegardé en offline
   ```
5. **Vérifie la queue SQLite :**
   ```python
   from sync.offline_queue import OfflineQueue
   queue = OfflineQueue()
   print(queue.get_stats())
   # {'pending_count': 1, ...}
   ```
6. **Redémarre Django**
7. **Attends 30s** (l'agent va sync automatiquement)
8. **Vérifie les logs :**
   ```
   ✓ 1 pointages synchronisés avec succès
   ```
9. **Vérifie l'admin** : le pointage doit apparaître !

### Test Multi-Employés

1. **Ajoute un 2e employé** dans l'admin (avec photo d'une autre personne)
2. **Génère son embedding** dans le shell Django
3. **Redémarre l'agent** (pour recharger les employés)
4. **Teste avec les 2 visages**

### Test Batch Sync

```bash
# Créer plusieurs pointages offline
curl -X POST http://localhost:8000/api/v1/attendance/sync-batch/ \
  -H "X-API-Key: vt_TON_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "attendances": [
      {
        "employee_id": "uuid-employee-1",
        "timestamp": "2025-12-23T08:00:00Z",
        "attendance_type": "entry",
        "confidence": 0.92,
        "offline_id": "test-offline-1"
      },
      {
        "employee_id": "uuid-employee-1",
        "timestamp": "2025-12-23T17:00:00Z",
        "attendance_type": "exit",
        "confidence": 0.88,
        "offline_id": "test-offline-2"
      }
    ]
  }'
```

---

## 🚀 PROCHAINES ÉTAPES

Une fois que tout fonctionne en local :

1. **Déploiement Cloud** (Heroku, AWS, DigitalOcean)
2. **Configuration HTTPS** (Let's Encrypt)
3. **Tests de charge** (combien d'agents simultanés ?)
4. **Monitoring** (Sentry, Datadog)
5. **Backups automatiques** (PostgreSQL + media files)

---

**Bon test ! 🎉** N'hésite pas si tu rencontres un problème !
