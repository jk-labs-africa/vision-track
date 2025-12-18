# 🚀 Guide de déploiement VisionTrack

## Déploiement en production

### Option 1: Serveur Linux (Ubuntu/Debian)

#### 1. Prérequis système

```bash
# Mise à jour du système
sudo apt update && sudo apt upgrade -y

# Installation des dépendances
sudo apt install -y python3.10 python3.10-venv python3-pip
sudo apt install -y postgresql postgresql-contrib
sudo apt install -y nginx
sudo apt install -y libpq-dev python3-dev
sudo apt install -y libsm6 libxext6 libxrender-dev  # Pour OpenCV
```

#### 2. Configuration PostgreSQL

```bash
# Se connecter à PostgreSQL
sudo -u postgres psql

# Créer la base et l'utilisateur
CREATE DATABASE visiontrack_db;
CREATE USER visiontrack_user WITH PASSWORD 'mot_de_passe_securise';
ALTER ROLE visiontrack_user SET client_encoding TO 'utf8';
ALTER ROLE visiontrack_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE visiontrack_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE visiontrack_db TO visiontrack_user;
\q
```

#### 3. Déploiement de l'application

```bash
# Créer un utilisateur dédié
sudo adduser visiontrack
sudo su - visiontrack

# Cloner le projet
git clone https://github.com/votre-repo/visiontrack.git
cd visiontrack

# Environnement virtuel
python3.10 -m venv venv
source venv/bin/activate

# Installation
pip install -r requirements.txt
pip install gunicorn

# Configuration
cp .env.example .env
nano .env  # Configurer avec les vrais paramètres

# Migrations
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic --noinput

# Créer un superutilisateur
python manage.py createsuperuser
```

#### 4. Configuration Gunicorn

Créer `/etc/systemd/system/visiontrack.service`:

```ini
[Unit]
Description=VisionTrack Gunicorn daemon
After=network.target

[Service]
User=visiontrack
Group=www-data
WorkingDirectory=/home/visiontrack/visiontrack
Environment="PATH=/home/visiontrack/visiontrack/venv/bin"
ExecStart=/home/visiontrack/visiontrack/venv/bin/gunicorn \
          --workers 3 \
          --bind unix:/home/visiontrack/visiontrack/visiontrack.sock \
          --timeout 120 \
          visiontrack.wsgi:application

[Install]
WantedBy=multi-user.target
```

Activer le service:

```bash
sudo systemctl start visiontrack
sudo systemctl enable visiontrack
sudo systemctl status visiontrack
```

#### 5. Configuration Nginx

Créer `/etc/nginx/sites-available/visiontrack`:

```nginx
server {
    listen 80;
    server_name votre-domaine.com;

    client_max_body_size 20M;

    location = /favicon.ico { access_log off; log_not_found off; }
    
    location /static/ {
        alias /home/visiontrack/visiontrack/staticfiles/;
    }
    
    location /media/ {
        alias /home/visiontrack/visiontrack/media/;
    }

    location / {
        include proxy_params;
        proxy_pass http://unix:/home/visiontrack/visiontrack/visiontrack.sock;
        proxy_read_timeout 300s;
        proxy_connect_timeout 300s;
    }
}
```

Activer le site:

```bash
sudo ln -s /etc/nginx/sites-available/visiontrack /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

#### 6. SSL avec Let's Encrypt

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d votre-domaine.com
```

### Option 2: Docker

#### Créer Dockerfile

```dockerfile
FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1

# Dépendances système pour OpenCV
RUN apt-get update && apt-get install -y \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libglib2.0-0 \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120", "visiontrack.wsgi:application"]
```

#### docker-compose.yml

```yaml
version: '3.8'

services:
  db:
    image: postgres:15
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      - POSTGRES_DB=visiontrack_db
      - POSTGRES_USER=visiontrack_user
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    
  web:
    build: .
    command: gunicorn visiontrack.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 120
    volumes:
      - .:/app
      - static_volume:/app/staticfiles
      - media_volume:/app/media
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - db
  
  nginx:
    image: nginx:latest
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - static_volume:/app/staticfiles
      - media_volume:/app/media
    ports:
      - "80:80"
    depends_on:
      - web

volumes:
  postgres_data:
  static_volume:
  media_volume:
```

Démarrage:

```bash
docker-compose up -d
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py createsuperuser
```

### Option 3: Heroku

```bash
# Installer Heroku CLI
curl https://cli-assets.heroku.com/install.sh | sh

# Login
heroku login

# Créer l'application
heroku create visiontrack-app

# Ajouter PostgreSQL
heroku addons:create heroku-postgresql:mini

# Configuration
heroku config:set SECRET_KEY="votre-clé-secrète"
heroku config:set DEBUG=False
heroku config:set ALLOWED_HOSTS="visiontrack-app.herokuapp.com"

# Déploiement
git push heroku main

# Migrations
heroku run python manage.py migrate
heroku run python manage.py createsuperuser

# Ouvrir l'app
heroku open
```

## 📊 Monitoring

### Configuration des logs

Ajouter à `settings_production.py`:

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/var/log/visiontrack/app.log',
            'maxBytes': 1024 * 1024 * 10,  # 10 MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['file'],
        'level': 'INFO',
    },
}
```

### Surveillance avec systemd

```bash
# Voir les logs en temps réel
sudo journalctl -u visiontrack -f

# Redémarrer le service
sudo systemctl restart visiontrack

# Vérifier le statut
sudo systemctl status visiontrack
```

## 🔒 Sécurité

### Checklist de sécurité

- [ ] DEBUG = False en production
- [ ] SECRET_KEY unique et sécurisée
- [ ] ALLOWED_HOSTS configuré correctement
- [ ] SSL/HTTPS activé
- [ ] Permissions fichiers correctes (media, static)
- [ ] Pare-feu configuré (UFW)
- [ ] PostgreSQL accessible uniquement en local
- [ ] Mots de passe forts
- [ ] Sauvegardes automatiques configurées
- [ ] Rate limiting activé
- [ ] CORS configuré si nécessaire

### Configuration UFW

```bash
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw enable
sudo ufw status
```

## 💾 Sauvegarde et restauration

### Sauvegarde base de données

```bash
# Backup
pg_dump -U visiontrack_user visiontrack_db > backup_$(date +%Y%m%d).sql

# Restauration
psql -U visiontrack_user visiontrack_db < backup_20250101.sql
```

### Sauvegarde fichiers media

```bash
# Backup
tar -czf media_backup_$(date +%Y%m%d).tar.gz media/

# Restauration
tar -xzf media_backup_20250101.tar.gz
```

### Script de backup automatique

Créer `/usr/local/bin/visiontrack-backup.sh`:

```bash
#!/bin/bash

BACKUP_DIR="/backups/visiontrack"
DATE=$(date +%Y%m%d_%H%M%S)

# Backup PostgreSQL
pg_dump -U visiontrack_user visiontrack_db | gzip > "$BACKUP_DIR/db_$DATE.sql.gz"

# Backup media files
tar -czf "$BACKUP_DIR/media_$DATE.tar.gz" /home/visiontrack/visiontrack/media/

# Garder seulement les 7 derniers backups
find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete

echo "Backup completed: $DATE"
```

Ajouter au crontab:

```bash
# Backup quotidien à 2h du matin
0 2 * * * /usr/local/bin/visiontrack-backup.sh
```

## 🔄 Mise à jour

### Processus de mise à jour

```bash
# Se connecter au serveur
ssh visiontrack@votre-serveur

# Aller dans le dossier
cd ~/visiontrack

# Sauvegarder
./backup.sh

# Récupérer les modifications
git pull origin main

# Activer l'environnement
source venv/bin/activate

# Mettre à jour les dépendances
pip install -r requirements.txt

# Migrations
python manage.py migrate

# Collecter les statiques
python manage.py collectstatic --noinput

# Redémarrer le service
sudo systemctl restart visiontrack

# Vérifier
sudo systemctl status visiontrack
```

## 📈 Optimisation des performances

### Configuration PostgreSQL

Éditer `/etc/postgresql/15/main/postgresql.conf`:

```conf
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1
effective_io_concurrency = 200
work_mem = 8MB
min_wal_size = 1GB
max_wal_size = 4GB
```

### Redis pour le cache (optionnel)

```bash
# Installer Redis
sudo apt install redis-server

# Configuration Django
pip install django-redis
```

Ajouter à `settings.py`:

```python
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": "redis://127.0.0.1:6379/1",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        }
    }
}
```

## 🆘 Troubleshooting

### Vérifier les logs

```bash
# Logs application
tail -f /var/log/visiontrack/app.log

# Logs Nginx
tail -f /var/log/nginx/error.log

# Logs systemd
sudo journalctl -u visiontrack -n 100

# Logs PostgreSQL
sudo tail -f /var/log/postgresql/postgresql-15-main.log
```

### Problèmes courants

**Service ne démarre pas:**
```bash
sudo systemctl status visiontrack
sudo journalctl -u visiontrack -n 50
```

**Erreur 502 Bad Gateway:**
- Vérifier que Gunicorn tourne
- Vérifier le socket Unix
- Vérifier les permissions

**Performances lentes:**
- Vérifier la charge CPU/RAM
- Optimiser les requêtes DB
- Augmenter les workers Gunicorn
- Activer le cache Redis

---

**Questions ? Consultez la documentation ou créez une issue sur GitHub.**
