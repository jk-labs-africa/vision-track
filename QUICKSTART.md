# 🚀 VisionTrack - Guide de Démarrage Rapide

## Version Production-Ready avec Django-Q2

Ce guide vous permet de démarrer VisionTrack en **5 minutes** avec toutes les fonctionnalités actives.

---

## 📋 Prérequis

- Python 3.9+
- PostgreSQL (ou compte Aiven Cloud)
- Redis

---

## ⚡ Installation Express

### 1. Cloner et installer les dépendances

```bash
cd visiontrack/cloud_portal
pip install -r requirements.txt
```

### 2. Installer Redis

**macOS:**
```bash
brew install redis
brew services start redis
redis-cli ping  # Doit retourner: PONG
```

**Ubuntu/Debian:**
```bash
sudo apt update && sudo apt install redis-server -y
sudo systemctl start redis-server
sudo systemctl enable redis-server
redis-cli ping  # Doit retourner: PONG
```

**Docker (alternative):**
```bash
docker run -d -p 6379:6379 --name redis redis:alpine
```

### 3. Configuration Base de Données

Créer `.env` dans `cloud_portal/` :

```bash
# PostgreSQL Aiven Cloud (ou local)
DATABASE_URL=postgresql://user:password@host:port/dbname

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Email (console pour tests)
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=VisionTrack <noreply@visiontrack.com>

# Site
SECRET_KEY=your-secret-key-here
DEBUG=True
SITE_URL=http://localhost:8000
ALLOWED_HOSTS=localhost,127.0.0.1
```

### 4. Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Créer un superuser (optionnel)

```bash
python manage.py createsuperuser
```

---

## 🎯 Démarrage des Services

**Vous avez besoin de 3 terminaux simultanés:**

### Terminal 1️⃣ : Serveur Django

```bash
cd cloud_portal
python manage.py runserver
```

✅ Interface disponible sur http://localhost:8000

### Terminal 2️⃣ : Worker Django-Q

```bash
cd cloud_portal
python manage.py qcluster
```

Vous devriez voir:
```
INFO Q Cluster visiontrack_cluster starting.
INFO Process-1 ready for work at 12345
INFO Process-2 ready for work at 12346
INFO Process-3 ready for work at 12347
INFO Process-4 ready for work at 12348
```

### Terminal 3️⃣ : Programmer les Tâches Quotidiennes

```bash
cd cloud_portal
python manage.py test_detection --task=schedule
```

Vous devriez voir:
```
🔍 Démarrage des tests VisionTrack

📅 Programmation des tâches quotidiennes...
✅ Tâches programmées (10h00 et 10h15 chaque jour)

🎉 Tests terminés
```

---

## 🧪 Test Rapide

### 1. Créer une Entreprise de Test

**Option A: Via Interface Web**
1. Aller sur http://localhost:8000/accounts/register/
2. Remplir le formulaire
3. Récupérer la clé API dans l'email (console)

**Option B: Via Django Shell**
```bash
python manage.py shell
```

```python
from django.contrib.auth.models import User
from companies.models import Company, Employee, Schedule, Attendance
from django.utils import timezone
from datetime import time, timedelta

# Créer utilisateur et entreprise
user = User.objects.create_user('demo', 'demo@example.com', 'demo123')
company = Company.objects.create(
    name='Démo Corp',
    owner=user,
    api_key='demo_api_key_123'
)

# Créer un horaire
schedule = Schedule.objects.create(
    company=company,
    name='Horaire Standard',
    work_start_time=time(9, 0),
    work_end_time=time(17, 0),
    monday=True, tuesday=True, wednesday=True, 
    thursday=True, friday=True
)

# Créer des employés
emp1 = Employee.objects.create(
    company=company,
    employee_id='EMP001',
    full_name='Jean Dupont',
    schedule=schedule
)

emp2 = Employee.objects.create(
    company=company,
    employee_id='EMP002',
    full_name='Marie Martin',
    schedule=schedule
)

print(f"✅ Entreprise créée: {company.name}")
print(f"✅ API Key: {company.api_key}")
print(f"✅ Employés: {emp1.full_name}, {emp2.full_name}")
```

### 2. Créer des Pointages de Test

```python
now = timezone.now()

# Pointage normal (9h00)
Attendance.objects.create(
    employee=emp1,
    attendance_type='ENTRÉE',
    timestamp=now.replace(hour=9, minute=0, second=0),
    confidence=0.95,
    status='NORMAL'
)

# Pointage en retard (9h20)
Attendance.objects.create(
    employee=emp2,
    attendance_type='ENTRÉE',
    timestamp=now.replace(hour=9, minute=20, second=0),
    confidence=0.92,
    status='NORMAL'  # Sera changé en RETARD par la tâche
)

print("✅ Pointages créés")
```

### 3. Tester la Détection des Retards

```bash
python manage.py test_detection --task=late
```

Vous devriez voir:
```
⏰ Détection des retards...
✅ 1 retard(s) détecté(s)
```

### 4. Tester la Détection des Absences

```bash
python manage.py test_detection --task=absences
```

### 5. Vérifier dans l'Interface

1. Se connecter: http://localhost:8000/dashboard/login/
   - Username: `demo`
   - Password: `demo123`

2. Aller sur **Présences** pour voir les pointages
3. Aller sur **Absences** pour voir la liste

---

## 📊 Vérifier que Tout Fonctionne

### ✅ Checklist

- [ ] Serveur Django démarre sans erreur
- [ ] Worker qcluster démarre et affiche 4 processes
- [ ] Tâches programmées visibles dans Django admin (`/admin/django_q/schedule/`)
- [ ] Interface accessible sur http://localhost:8000
- [ ] Inscription crée une entreprise et affiche l'API key
- [ ] Détection des retards fonctionne
- [ ] Détection des absences fonctionne
- [ ] Export CSV télécharge un fichier
- [ ] Export PDF génère un document

### 🔍 Vérifier les Tâches Programmées

```bash
python manage.py shell
```

```python
from django_q.models import Schedule

# Voir les tâches programmées
for task in Schedule.objects.all():
    print(f"{task.name} - {task.schedule_type} - {task.func}")
```

Vous devriez voir:
```
visiontrack_detect_late - D - dashboard.tasks.detect_late_arrivals
visiontrack_detect_absences - D - dashboard.tasks.detect_absences
```

---

## 📧 Configuration Email Production

Pour envoyer de vrais emails, modifier `.env`:

**Gmail:**
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password  # Pas le mot de passe normal !
```

**SendGrid:**
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=your-sendgrid-api-key
```

**AWS SES:**
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=email-smtp.us-east-1.amazonaws.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-aws-access-key
EMAIL_HOST_PASSWORD=your-aws-secret-key
```

---

## 🎨 URLs Importantes

| Page | URL | Description |
|------|-----|-------------|
| Accueil | http://localhost:8000/ | Page d'accueil |
| Inscription | http://localhost:8000/accounts/register/ | Créer une entreprise |
| Dashboard | http://localhost:8000/dashboard/ | Interface principale |
| Employés | http://localhost:8000/dashboard/employees/ | Gestion employés |
| Présences | http://localhost:8000/dashboard/attendance/ | Liste des pointages |
| Absences | http://localhost:8000/dashboard/absences/ | Gestion des absences |
| Admin Django | http://localhost:8000/admin/ | Administration |

---

## 🐛 Troubleshooting

### Redis ne démarre pas
```bash
# Vérifier le statut
redis-cli ping

# macOS
brew services restart redis

# Linux
sudo systemctl restart redis-server
```

### Le worker qcluster ne démarre pas
```bash
# Tester la connexion Redis
python manage.py shell
```
```python
from django_q.conf import redis_client
redis_client.ping()  # Doit retourner True
```

### Les tâches ne s'exécutent pas
```bash
# Vérifier les logs du qcluster
# Dans le terminal 2, vous devriez voir:
# INFO Q Cluster visiontrack_cluster starting.
# INFO Process-1 ready for work at 12345

# Vérifier les tâches programmées
python manage.py shell
```
```python
from django_q.models import Schedule
Schedule.objects.all()  # Doit retourner 2 tâches
```

### Les emails ne s'affichent pas
Si `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend`, les emails s'affichent dans le terminal du serveur Django (Terminal 1), pas dans le terminal du qcluster.

### Erreur de migration
```bash
# Recréer les migrations
python manage.py makemigrations
python manage.py migrate

# Si ça persiste, supprimer la base et recommencer
python manage.py flush
python manage.py migrate
```

---

## 📚 Documentation Complète

- **API Documentation:** `API_DOCUMENTATION.md`
- **Django-Q Setup:** `SETUP_DJANGO_Q.md`
- **Agent Local Setup:** `SETUP_AGENT.md`
- **Raspberry Pi:** `DEPLOYMENT_RASPBERRY.md`
- **Production:** `PRODUCTION_SETUP.md`

---

## 🎉 Vous êtes Prêt !

Le système est maintenant opérationnel avec:
- ✅ Inscription automatique des entreprises
- ✅ Détection automatique des retards et absences
- ✅ Export CSV et PDF
- ✅ Notifications email
- ✅ Interface complète de gestion

**Prochaine étape:** Installer l'agent local sur Raspberry Pi (voir `SETUP_AGENT.md`)
