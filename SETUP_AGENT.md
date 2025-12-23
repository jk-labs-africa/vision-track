# 🚀 Guide de Setup - Agent Local VisionTrack

## 📋 Prérequis

- **Python 3.10+** installé
- **Webcam** ou **Caméra IP** fonctionnelle
- **Clé API** obtenue depuis le portail cloud
- **Connexion internet** (pour première sync, puis mode offline possible)

---

## 📥 Installation

### 1. Créer un environnement virtuel

```bash
cd local_agent
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 3. Configuration

Éditez `settings.json` :

```json
{
  "company": {
    "api_key": "VT_your_api_key_here",  // ⚠️ REQUIS
    "cloud_url": "https://visiontrack-cloud.com"
  },
  
  "camera": {
    "source_type": "webcam",  // "webcam" ou "ip"
    "webcam_index": 0,        // 0 = première webcam
    "ip_url": "rtsp://admin:password@192.168.1.100:554/stream1",
    "fallback_webcam": true   // Basculer sur webcam si IP échoue
  },
  
  "recognition": {
    "confidence_threshold": 0.75,  // 0.0 à 1.0
    "cooldown_minutes": 5          // Anti-double pointage
  }
}
```

---

## 🎥 Configuration Caméra

### Webcam USB

```json
{
  "source_type": "webcam",
  "webcam_index": 0  // Essayez 0, 1, 2...
}
```

**Tester la webcam :**
```bash
python -c "import cv2; cap = cv2.VideoCapture(0); print('OK' if cap.isOpened() else 'ERREUR')"
```

### Caméra IP (Tapo C200, Hikvision, etc.)

```json
{
  "source_type": "ip",
  "ip_url": "rtsp://admin:password@192.168.1.100:554/stream1"
}
```

**Formats d'URL supportés :**

**TP-Link Tapo C200 :**
```
rtsp://admin:your_password@192.168.1.100:554/stream1  (haute qualité)
rtsp://admin:your_password@192.168.1.100:554/stream2  (basse qualité)
```

**Hikvision :**
```
rtsp://admin:password@192.168.1.64:554/Streaming/Channels/101
```

**Dahua :**
```
rtsp://admin:password@192.168.1.108:554/cam/realmonitor?channel=1&subtype=0
```

**Generic HTTP :**
```
http://192.168.1.100:8080/video
```

---

## 🚀 Démarrage

### Lancement simple

```bash
python main.py
```

### Lancement avec logs détaillés

```bash
python main.py 2>&1 | tee agent.log
```

### En arrière-plan (Linux/macOS)

```bash
nohup python main.py &
```

---

## 🖥️ Interface

L'agent affiche une fenêtre vidéo avec :

- **Rectangles verts** : Visage identifié (pointage autorisé)
- **Rectangles orange** : Visage identifié (cooldown actif)
- **FPS** : Performance en temps réel
- **Compteur de sync** : Pointages en attente si offline

**Raccourcis :**
- **Q** : Quitter proprement
- **Ctrl+C** : Arrêt d'urgence

---

## 📊 Fonctionnement

### 1. Démarrage

1. Connexion au cloud
2. Enregistrement de l'agent
3. Téléchargement des employés (photos + embeddings)
4. Démarrage caméra
5. Lancement de la reconnaissance

### 2. Mode Online

- **Détection** → **Reconnaissance** → **Envoi immédiat au cloud**
- Confirmation sonore (beep)
- Cooldown de 5 minutes par employé

### 3. Mode Offline (automatique)

- **Détection** → **Reconnaissance** → **Stockage local SQLite**
- Synchronisation auto toutes les 30 secondes
- Aucune perte de données

### 4. Reconnexion Auto

- Vérification régulière de la connexion cloud
- Resynchronisation automatique des employés
- Envoi batch des pointages en attente

---

## 🔧 Dépannage

### ❌ "Impossible de connecter la caméra"

**Webcam :**
```bash
# Lister les caméras disponibles
python -c "import cv2; [print(f'Caméra {i}: {cv2.VideoCapture(i).isOpened()}') for i in range(5)]"
```

**Caméra IP :**
- Vérifiez l'URL RTSP avec VLC : `vlc rtsp://...`
- Testez le ping : `ping 192.168.1.100`
- Vérifiez les identifiants
- Activez RTSP dans les paramètres de la caméra

### ❌ "Module 'deepface' not found"

```bash
pip install deepface tensorflow
```

### ❌ "API Key invalide"

1. Vérifiez que vous avez copié la clé complète (`VT_...`)
2. Connectez-vous au portail cloud et régénérez la clé
3. Mettez à jour `settings.json`

### ❌ "Aucune reconnaissance"

1. Vérifiez que des employés ont été ajoutés dans le cloud
2. Vérifiez que les photos sont de bonne qualité
3. Réduisez `confidence_threshold` dans `settings.json`
4. Assurez-vous que le visage est bien éclairé et face caméra

### 🐛 Logs détaillés

```bash
# Modifier settings.json
"agent": {
  "log_level": "DEBUG"  // INFO, DEBUG, WARNING, ERROR
}
```

---

## 📈 Optimisation Performance

### Réduire la charge CPU

```json
"recognition": {
  "frame_skip": 5,  // Traiter 1 frame sur 5 (au lieu de 3)
  "detector_backend": "opencv"  // Plus rapide que mtcnn
}
```

### Améliorer la précision

```json
"recognition": {
  "confidence_threshold": 0.80,  // Plus strict
  "model_name": "Facenet512"     // Modèle plus précis
}
```

### Caméra IP - Basse résolution

```json
"camera": {
  "ip_url": "rtsp://admin:pass@ip:554/stream2"  // stream2 = basse qualité
}
```

---

## 🔐 Sécurité

- **Ne partagez JAMAIS votre API Key**
- Ajoutez `settings.json` à `.gitignore`
- Utilisez HTTPS pour le cloud (pas HTTP)
- Changez les mots de passe par défaut des caméras IP

---

## 🆘 Support

**Logs :**
```bash
cat agent.log
```

**Statistiques SQLite :**
```bash
sqlite3 data/offline.db "SELECT COUNT(*) FROM offline_attendances WHERE synced=0;"
```

**Infos système :**
```bash
python --version
pip list | grep -E "opencv|deepface|tensorflow"
```

---

## 🎯 Checklist de Premier Lancement

- [ ] Python 3.10+ installé
- [ ] Environnement virtuel créé
- [ ] `requirements.txt` installé
- [ ] `settings.json` configuré avec API Key
- [ ] Caméra testée (webcam ou IP)
- [ ] Au moins 1 employé ajouté dans le cloud
- [ ] Connexion internet active
- [ ] `python main.py` lancé

**🎉 Si tout est vert, vous êtes prêt !**
