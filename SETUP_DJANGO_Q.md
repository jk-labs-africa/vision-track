# Configuration Django-Q + Redis

## Installation

### 1. Installer Redis

**macOS:**
```bash
brew install redis
brew services start redis
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install redis-server
sudo systemctl start redis-server
sudo systemctl enable redis-server
```

**Docker:**
```bash
docker run -d -p 6379:6379 --name redis redis:alpine
```

### 2. Vérifier que Redis fonctionne

```bash
redis-cli ping
# Doit retourner: PONG
```

### 3. Installer les dépendances Python

```bash
cd cloud_portal
pip install -r requirements.txt
```

## Configuration

### Variables d'environnement

Ajouter dans votre `.env` :

```bash
# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Email Configuration (optionnel pour les tests)
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
# Ou pour production:
# EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
# EMAIL_HOST=smtp.gmail.com
# EMAIL_PORT=587
# EMAIL_USE_TLS=True
# EMAIL_HOST_USER=your-email@gmail.com
# EMAIL_HOST_PASSWORD=your-app-password

# Site URL pour les liens dans les emails
SITE_URL=http://localhost:8000
```

## Migrations

```bash
cd cloud_portal
python manage.py makemigrations
python manage.py migrate
```

## Démarrage

### Terminal 1 : Serveur Django

```bash
cd cloud_portal
python manage.py runserver
```

### Terminal 2 : Worker Django-Q

```bash
cd cloud_portal
python manage.py qcluster
```

Vous devriez voir :
```
INFO Q Cluster visiontrack_cluster starting.
INFO Process-1 ready for work at 12345
INFO Process-2 ready for work at 12346
INFO Process-3 ready for work at 12347
INFO Process-4 ready for work at 12348
```

### Terminal 3 : Programmer les tâches quotidiennes

```bash
cd cloud_portal
python manage.py shell
```

Dans le shell Python :

```python
from dashboard.tasks import schedule_daily_tasks
schedule_daily_tasks()
exit()
```

## Tests

### Test manuel de détection

```bash
# Tester la détection des retards
python manage.py test_detection --task=late

# Tester la détection des absences
python manage.py test_detection --task=absences

# Tester les deux
python manage.py test_detection --task=both

# Programmer les tâches quotidiennes
python manage.py test_detection --task=schedule
```

### Créer des données de test

```python
from django.contrib.auth.models import User
from companies.models import Company, Employee, Schedule, Attendance
from django.utils import timezone
from datetime import time, timedelta

# Créer une entreprise de test
user = User.objects.create_user('test', 'test@example.com', 'password123')
company = Company.objects.create(name='Test Corp', owner=user, api_key='test123')

# Créer un horaire
schedule = Schedule.objects.create(
    company=company,
    name='Horaire Standard',
    work_start_time=time(9, 0),
    work_end_time=time(17, 0),
    monday=True, tuesday=True, wednesday=True, thursday=True, friday=True
)

# Créer un employé
employee = Employee.objects.create(
    company=company,
    employee_id='EMP001',
    full_name='Jean Dupont',
    schedule=schedule
)

# Créer un pointage en retard (9h20)
now = timezone.now()
late_time = now.replace(hour=9, minute=20, second=0, microsecond=0)
Attendance.objects.create(
    employee=employee,
    attendance_type='ENTRÉE',
    timestamp=late_time,
    confidence=0.95,
    status='NORMAL'  # Sera changé en RETARD par la tâche
)
```

## Vérification dans l'admin Django

1. Accéder à http://localhost:8000/admin/
2. Aller dans **Django Q** > **Scheduled tasks**
3. Vous devriez voir :
   - `visiontrack_detect_late` - Quotidien à 10h00
   - `visiontrack_detect_absences` - Quotidien à 10h15

## Monitoring

### Voir les tâches en cours

```bash
python manage.py shell
```

```python
from django_q.models import Task, Schedule, ORM

# Voir les tâches programmées
Schedule.objects.all()

# Voir l'historique des tâches
Task.objects.all().order_by('-started')

# Voir les dernières tâches
for task in Task.objects.all()[:10]:
    print(f"{task.name} - {task.success} - {task.result}")
```

### Logs

Les logs apparaissent dans le terminal du qcluster :

```
INFO Q Cluster visiontrack_cluster starting.
INFO 🔍 Détection des retards du jour...
INFO ⏰ Retard détecté: Jean Dupont (20 min)
INFO 📧 Notification retard envoyée pour Jean Dupont
INFO ✅ Détection terminée: 1 retards détectés
```

## Troubleshooting

### Redis ne démarre pas

```bash
# Vérifier le statut
redis-cli ping

# Redémarrer
brew services restart redis  # macOS
sudo systemctl restart redis-server  # Linux
```

### Le worker ne démarre pas

```bash
# Vérifier les connexions Redis
python manage.py shell
```

```python
from django_q.conf import redis_client
redis_client.ping()  # Doit retourner True
```

### Les emails ne sont pas envoyés

Pour les tests, utiliser le backend console :
```python
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
```

Les emails s'afficheront dans le terminal du serveur Django.

## Production

Pour la production, voir [PRODUCTION_SETUP.md](PRODUCTION_SETUP.md) pour :
- Configuration Redis sécurisée
- Systemd services pour Django et qcluster
- Configuration SMTP réelle
- Monitoring avec Supervisor ou systemd
