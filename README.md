# VisionTrack 👁️

> Système intelligent de pointage par reconnaissance faciale

[![Django](https://img.shields.io/badge/Django-5.0+-green.svg)](https://www.djangoproject.com/)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-blue.svg)](https://www.postgresql.org/)

## 🎯 Description

VisionTrack est une application web moderne de gestion des présences par reconnaissance faciale. Elle utilise l'intelligence artificielle pour identifier automatiquement les employés et enregistrer leurs heures d'entrée/sortie.

### ✨ Fonctionnalités principales

- ✅ Reconnaissance faciale en temps réel (OpenCV + DeepFace)
- ✅ Gestion complète des employés avec photos de référence
- ✅ Enregistrement automatique des pointages (entrée/sortie)
- ✅ Comparaison avec les emplois du temps
- ✅ Détection automatique des retards
- ✅ Dashboard moderne avec statistiques temps réel
- ✅ Système de cooldown (évite les doubles pointages)
- ✅ Interface intuitive avec Tailwind CSS + DaisyUI
- ✅ Threading optimisé pour les performances
- ✅ Support caméra IP (RTSP) et Webcam

## 🏗️ Architecture

```
visiontrack/
├── manage.py
├── requirements.txt
├── .env.example
├── visiontrack/
│   ├── settings.py          # Configuration Django
│   ├── urls.py              # Routes principales
│   └── wsgi.py
├── core/                    # Application principale
│   ├── models.py            # Modèles (Employee, Schedule, Attendance)
│   ├── views.py             # Vues et APIs
│   ├── urls.py              # Routes
│   ├── admin.py             # Interface admin
│   └── services.py          # Services métier
├── vision/                  # Moteur de reconnaissance
│   ├── engine.py            # FaceRecognitionEngine
│   └── __init__.py
├── templates/               # Templates HTML
│   ├── base.html
│   ├── dashboard.html
│   ├── employees/
│   ├── attendances/
│   ├── camera/
│   └── reports/
├── media/                   # Fichiers uploadés
│   └── references/          # Photos de référence
└── static/                  # Fichiers statiques
```

## 🚀 Installation

### Prérequis

- Python 3.10+
- PostgreSQL 15+
- Webcam ou caméra IP
- 4GB RAM minimum (8GB recommandé)

### 1. Cloner et configurer l'environnement

```bash
# Créer et activer l'environnement virtuel
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# ou
venv\Scripts\activate  # Windows

# Installer les dépendances
pip install -r requirements.txt
```

### 2. Configuration de la base de données

```bash
# Créer la base de données PostgreSQL
createdb visiontrack_db

# Ou via psql
psql -U postgres
CREATE DATABASE visiontrack_db;
CREATE USER visiontrack_user WITH PASSWORD 'votre_mot_de_passe';
GRANT ALL PRIVILEGES ON DATABASE visiontrack_db TO visiontrack_user;
\q
```

### 3. Configuration de l'application

```bash
# Copier le fichier d'exemple
cp .env.example .env

# Éditer le fichier .env avec vos paramètres
nano .env
```

### 4. Migrations et setup initial

```bash
# Appliquer les migrations
python manage.py makemigrations
python manage.py migrate

# Créer un superutilisateur
python manage.py createsuperuser

# Collecter les fichiers statiques
python manage.py collectstatic --noinput

# Créer les dossiers media
mkdir -p media/references media/captures
```

### 5. Lancement

```bash
# Mode développement
python manage.py runserver

# Accéder à l'application
# http://127.0.0.1:8000
```

## 📖 Utilisation

### Ajouter un employé

1. Aller dans **Employés** > **Nouvel employé**
2. Remplir les informations (nom, prénom, email, etc.)
3. **Important**: Uploader une photo de face, claire, bien éclairée
4. Le système génère automatiquement l'embedding facial

### Démarrer la reconnaissance

1. Aller dans **Caméra en direct**
2. Cliquer sur **Démarrer**
3. Le système détecte et identifie automatiquement les visages
4. Les pointages sont enregistrés automatiquement

### Consulter les logs

- **Tableau de bord**: Vue d'ensemble en temps réel
- **Pointages**: Historique complet avec filtres
- **Rapports**: Génération de rapports d'assiduité

## ⚙️ Configuration avancée

### Variables d'environnement (.env)

```bash
# Base de données
DB_NAME=visiontrack_db
DB_USER=postgres
DB_PASSWORD=votre_mot_de_passe
DB_HOST=localhost
DB_PORT=5432

# Django
SECRET_KEY=votre-clé-secrète-très-longue
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Vision
FACE_DETECTION_CONFIDENCE=0.6      # Seuil de détection (0-1)
FACE_RECOGNITION_THRESHOLD=0.4     # Seuil de reconnaissance (0-1)
COOLDOWN_MINUTES=5                  # Temps entre 2 pointages
FRAME_SKIP=10                       # Traiter 1 frame sur N
```

### Optimisation des performances

**Pour améliorer la vitesse:**
- Augmenter `FRAME_SKIP` (ex: 15-20)
- Réduire la résolution de la caméra
- Utiliser un GPU (tensorflow-gpu)

**Pour améliorer la précision:**
- Diminuer `FACE_RECOGNITION_THRESHOLD` (ex: 0.3)
- Augmenter `FACE_DETECTION_CONFIDENCE`
- Utiliser des photos de meilleure qualité

### Support caméra IP

Pour utiliser une caméra IP (RTSP):

```python
# Dans l'interface, sélectionner "Caméra IP"
# Ou via code:
rtsp://username:password@ip_address:port/stream
```

## 🧪 Tests et debugging

```bash
# Tester la reconnaissance sur une image
python manage.py shell
>>> from core.services import FaceEmbeddingService
>>> service = FaceEmbeddingService()
>>> embedding = service.generate_embedding('path/to/image.jpg')
>>> print(f"Embedding dimension: {len(embedding)}")

# Vérifier les employés avec embedding
>>> from core.models import Employee
>>> Employee.objects.filter(face_embedding__isnull=False).count()
```

## 🎨 Personnalisation du design

L'interface utilise **Tailwind CSS** et **DaisyUI**. Pour changer le thème:

```html
<!-- Dans templates/base.html -->
<html lang="fr" data-theme="corporate">
<!-- Thèmes disponibles: light, dark, cupcake, corporate, etc. -->
```

## 📊 Modèles de données

### Employee
- Informations personnelles (nom, email, téléphone)
- Photo de référence
- Embedding facial (vecteur 128D avec Facenet)

### Schedule
- Horaires par jour de la semaine
- Tolérance de retard configurable
- Lié à un employé

### Attendance
- Timestamp précis
- Type: ENTRÉE ou SORTIE
- Statut: À L'HEURE, RETARD, AVANCE
- Confiance de reconnaissance (0-1)

## 🔒 Sécurité

- ✅ Protection CSRF activée
- ✅ Validation des uploads (types de fichiers)
- ✅ Authentification requise pour l'admin
- ⚠️ En production: désactiver DEBUG et configurer ALLOWED_HOSTS
- ⚠️ Utiliser HTTPS pour les caméras IP

## 🛠️ Technologies utilisées

- **Backend**: Django 5.0+
- **Base de données**: PostgreSQL avec pgvector
- **Vision**: OpenCV, DeepFace, cvzone
- **ML**: TensorFlow, Facenet
- **Frontend**: Tailwind CSS, DaisyUI, Font Awesome
- **Serveur**: Gunicorn + Whitenoise (production)

## 📝 TODO / Roadmap

- [ ] Export PDF des rapports
- [ ] Notifications par email
- [ ] API REST complète
- [ ] Application mobile (React Native)
- [ ] Support multi-caméras
- [ ] Détection de masque facial
- [ ] Intégration avec systèmes RH
- [ ] Dashboard analytics avancé

## 🐛 Problèmes connus

**"Aucun visage détecté":**
- Vérifier la luminosité de la photo
- S'assurer que le visage est de face
- Essayer avec une photo de meilleure qualité

**Performances lentes:**
- Augmenter FRAME_SKIP
- Réduire la résolution de la caméra
- Vérifier la charge CPU

**Erreur "Cannot connect to camera":**
- Vérifier que la caméra est branchée
- Tester avec un autre index (0, 1, 2...)
- Vérifier les permissions système

## 📄 Licence

Ce projet est un MVP (Minimum Viable Product) à usage éducatif et démonstratif.

## 👨‍💻 Auteur

Développé avec ❤️ par un Expert Senior en Data Engineering & Computer Vision

## 🆘 Support

Pour toute question ou problème:
- Vérifier les logs: `tail -f visiontrack.log`
- Consulter la documentation Django
- Vérifier la configuration DeepFace

---

**⚡ VisionTrack - Le futur du pointage intelligent**
