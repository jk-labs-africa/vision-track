# VisionTrack

Pointage des employés par reconnaissance faciale, pour plusieurs entreprises. Un agent installé sur un PC ou un Raspberry Pi reconnaît les visages devant la caméra et envoie les pointages à un portail web, qui gère les employés, les horaires, les retards et les absences.

## Structure

- `local_agent/` : l'agent sur site. Il lit une webcam ou une caméra IP (RTSP), reconnaît les visages avec DeepFace (Facenet) et envoie les pointages au portail. Sans connexion, ils sont gardés dans une base SQLite locale et envoyés au retour du réseau.
- `cloud_portal/` : le portail Django. API REST pour les agents (authentification par clé API), tableau de bord, horaires, détection des retards et absences, export CSV, notifications par email.

## Lancer le portail

Prérequis : Python 3.10+, PostgreSQL, Redis.

```bash
cd cloud_portal
pip install -r requirements.txt
cp .env.example .env    # renseigner la base de données et SECRET_KEY
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Créer ensuite une entreprise et ses employés, avec une photo de référence par personne. La clé API de l'entreprise sert à connecter l'agent.

## Lancer l'agent

```bash
cd local_agent
pip install -r requirements.txt
python main.py
```

L'adresse du portail, la clé API et la source vidéo se règlent dans `local_agent/settings.json`.

## Stack

Django, Django REST Framework, PostgreSQL, Redis, django-q2, OpenCV, DeepFace, TensorFlow, Tailwind CSS et DaisyUI.
