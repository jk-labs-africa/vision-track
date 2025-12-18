# Guide de démarrage rapide VisionTrack

## 🚀 Installation en 5 minutes

### 1. Prérequis
```bash
# Vérifier Python (>= 3.10)
python3 --version

# Vérifier PostgreSQL
psql --version

# Installer PostgreSQL si nécessaire (macOS)
brew install postgresql
brew services start postgresql
```

### 2. Installation automatique
```bash
# Rendre le script exécutable
chmod +x setup.sh

# Lancer l'installation
./setup.sh
```

### 3. Configuration de la base de données

**Option A - Automatique:**
```bash
createdb visiontrack_db
```

**Option B - Manuel:**
```bash
psql -U postgres
CREATE DATABASE visiontrack_db;
\q
```

### 4. Configuration .env

Éditer le fichier `.env`:
```bash
DB_NAME=visiontrack_db
DB_USER=postgres
DB_PASSWORD=votre_mot_de_passe
DB_HOST=localhost
DB_PORT=5432

SECRET_KEY=générer-une-clé-secrète-longue
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

### 5. Démarrage

```bash
# Méthode 1: Script
chmod +x start.sh
./start.sh

# Méthode 2: Manuel
source venv/bin/activate
python manage.py runserver
```

### 6. Premier employé

1. Ouvrir http://127.0.0.1:8000
2. Aller dans **Employés** > **Nouvel employé**
3. Remplir le formulaire
4. **Uploader une photo claire du visage**
5. Sauvegarder

### 7. Tester la reconnaissance

1. Aller dans **Caméra en direct**
2. Cliquer sur **Démarrer**
3. Placer le visage devant la caméra
4. Le système devrait identifier l'employé

## 📸 Conseils pour les photos

✅ **BON:**
- Visage de face
- Bonne luminosité
- Expression neutre
- Pas de lunettes de soleil
- Fond simple

❌ **MAUVAIS:**
- Photo de profil
- Contre-jour
- Flou
- Lunettes réfléchissantes
- Masque

## 🔧 Résolution de problèmes

### "No module named 'cv2'"
```bash
pip install opencv-python
```

### "Cannot connect to database"
```bash
# Vérifier que PostgreSQL tourne
brew services list  # macOS
sudo systemctl status postgresql  # Linux

# Vérifier les credentials dans .env
```

### "Aucun visage détecté"
- Améliorer l'éclairage
- Utiliser une meilleure photo
- Vérifier que le visage est bien visible

### Erreur caméra
```bash
# Tester avec un autre index
# Dans l'interface: essayer Webcam (1) au lieu de (0)
```

## 🎯 Prochaines étapes

1. Ajouter plusieurs employés
2. Configurer les horaires dans l'admin Django
3. Tester le pointage automatique
4. Consulter les statistiques

## 📚 Ressources

- Documentation Django: https://docs.djangoproject.com
- DeepFace: https://github.com/serengil/deepface
- Tailwind CSS: https://tailwindcss.com
- DaisyUI: https://daisyui.com

## 🆘 Support

En cas de problème:
1. Vérifier les logs Django
2. Consulter le README.md
3. Vérifier la configuration .env
4. Tester avec des images de meilleure qualité
