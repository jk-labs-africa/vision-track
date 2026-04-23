VisionTrack
===========

Système intelligent de pointage par reconnaissance faciale

**Auteur : Josué Kouassi, ML Engineer & AI Engineer**

Email : josue.kouassi.ds@gmail.com

---

## Description

VisionTrack est une application web moderne de gestion des présences par reconnaissance faciale. Elle utilise l'intelligence artificielle pour identifier automatiquement les employés et enregistrer leurs heures d'entrée/sortie.

### Fonctionnalités principales

- Reconnaissance faciale en temps réel (OpenCV, DeepFace)
- Gestion des employés avec photos de référence
- Enregistrement automatique des entrées/sorties
- Comparaison avec les emplois du temps
- Détection automatique des retards et absences
- Dashboard moderne avec statistiques
- Système de cooldown (anti-double pointage)
- Interface utilisateur avec Tailwind CSS et DaisyUI
- Support caméra IP (RTSP) et Webcam

## Architecture du projet

```
visiontrack/
├── cloud_portal/ # Portail cloud Django (API, UI, gestion)
│ ├── accounts/ # Authentification et gestion utilisateurs
│ ├── api/ # API REST pour agent local
│ ├── companies/ # Gestion multi-entreprises, employés, pointages
│ ├── dashboard/ # Dashboard, exports, tâches planifiées
│ ├── templates/ # Templates HTML (Tailwind, DaisyUI)
│ ├── media/ # Photos, captures, références
│ └── ...
├── local_agent/ # Agent local (Raspberry Pi, PC)
│ ├── vision/ # Moteur de reconnaissance faciale
│ ├── sync/ # Synchronisation cloud/offline
│ └── data/ # Données locales (embeddings, device_id)
└── static/ # Fichiers statiques
```

## Installation rapide

### Prérequis

- Python 3.10+
- PostgreSQL 15+
- Redis (pour tâches asynchrones)
- Webcam ou caméra IP
- 4GB RAM minimum (8GB recommandé)

### 1. Cloner le dépôt et installer les dépendances

```bash
git clone <ce-repo>
cd visiontrack/cloud_portal
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configurer la base de données et l'environnement

Créer la base PostgreSQL et renseigner les variables dans `.env` (voir `.env.example`).

```bash
cp .env.example .env
# Modifier .env selon votre config
```

### 3. Appliquer les migrations et créer un superutilisateur

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

### 4. Lancer le serveur

```bash
python manage.py runserver
# Accès : http://127.0.0.1:8000
```

## Utilisation

1. Ajoutez des employés via l'interface admin ou dashboard.
2. Uploadez une photo de référence pour chaque employé.
3. Lancez la reconnaissance depuis le dashboard ou l'agent local.
4. Consultez les pointages et rapports dans le dashboard.

## Configuration avancée

Voir le fichier `.env.example` pour toutes les variables disponibles (base de données, Redis, sécurité, vision, etc.).

## Tests et debugging

Pour tester la reconnaissance ou le pipeline, utilisez les commandes Django classiques (`shell`, `test`, etc.).

## Personnalisation du design

L'interface est basée sur Tailwind CSS et DaisyUI. Le thème peut être modifié dans `base.html`.

## Modèles de données principaux

- **Employee** : nom, email, photo, embedding facial
- **Schedule** : horaires, tolérance de retard, employé lié
- **Attendance** : timestamp, type (entrée/sortie), statut, confiance

## Sécurité

- Protection CSRF activée
- Validation des uploads
- Authentification requise pour l'admin
- En production : désactiver DEBUG et configurer ALLOWED_HOSTS
- Utiliser HTTPS pour les caméras IP

## Technologies principales

- Backend : Django 5.0+
- Base de données : PostgreSQL (pgvector)
- Vision : OpenCV, DeepFace, TensorFlow
- Frontend : Tailwind CSS, DaisyUI
- Serveur : Gunicorn + Whitenoise

## Roadmap

- Export PDF des rapports
- Notifications par email
- API REST complète
- Application mobile (React Native)
- Support multi-caméras
- Détection de masque facial
- Intégration RH
- Dashboard analytics avancé

## Problèmes connus

- Vérifier la qualité et la luminosité des photos pour la reconnaissance
- Adapter FRAME_SKIP et la résolution pour les performances
- Vérifier la connexion caméra et les permissions système

## Dockerisation (optionnelle)

Un exemple minimal de Dockerfile pour déploiement :

```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY cloud_portal/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY cloud_portal /app/cloud_portal
WORKDIR /app/cloud_portal
CMD ["gunicorn", "cloud_portal.wsgi:application", "--bind", "0.0.0.0:8000"]
```

Adaptez la configuration (volumes, variables d'environnement, base de données) selon vos besoins.

---

## Auteur

**Josué Kouassi**
*ML Engineer & AI Engineer*

Email : josue.kouassi.ds@gmail.com
