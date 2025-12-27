# 🍓 VisionTrack - Configuration Production (Raspberry Pi + Tapo C200)

## 📋 Vue d'Ensemble

**Architecture de déploiement recommandée** pour installations clients réelles :

```
┌──────────────────────────────────────────────────────┐
│                    CLOUD PORTAL                      │
│  Django + PostgreSQL (Aiven) + Tailwind/DaisyUI    │
│         https://visiontrack-cloud.com                │
└────────────────┬─────────────────────────────────────┘
                 │ API REST (X-API-Key)
                 │
    ┌────────────┴────────────┐
    │   RÉSEAU ENTREPRISE     │
    │   192.168.1.0/24        │
    └──┬─────────────────┬────┘
       │                 │
   ┌───┴─────────────┐  │
   │ Raspberry Pi 4  │  │
   │  (Agent Local)  │  │
   │  192.168.1.50   │  │
   └───┬─────────────┘  │
       │ RTSP           │
   ┌───┴─────────────┐  │
   │  Tapo C200      │  │
   │  (Caméra WiFi)  │  │
   │  192.168.1.100  │  │
   └─────────────────┘  │
```

---

## 💰 Coût par Installation

| Composant | Prix | Détails |
|-----------|------|---------|
| Raspberry Pi 4 (4GB) | 90€ | Ordinateur principal |
| Carte SD 32GB | 15€ | Système + données |
| Alimentation USB-C | 10€ | 5V 3A officielle |
| Boîtier + ventilateur | 15€ | Protection + refroidissement |
| Tapo C200 | 40€ | Caméra WiFi 1080p RTSP |
| **TOTAL** | **170€** | **Par point de contrôle** |

**Comparaison** :
- Pointeuse biométrique classique : **1000-2500€**
- **Économie : 830-2330€** (5x à 15x moins cher)

---

## 🔧 Configuration Raspberry Pi

### settings.json (Agent Local)

```json
{
  "company": {
    "api_key": "",
    "cloud_url": "https://visiontrack-cloud.com"
  },
  
  "camera": {
    "source_type": "ip",
    "ip_url": "rtsp://admin:VotreMotDePasse@192.168.1.100:554/stream2",
    "fallback_webcam": false,
    "reconnect_attempts": 5,
    "reconnect_delay": 3
  },
  
  "recognition": {
    "confidence_threshold": 0.75,
    "model_name": "Facenet",
    "detector_backend": "opencv",
    "frame_skip": 5,
    "cooldown_minutes": 1
  },
  
  "sync": {
    "check_interval_seconds": 60,
    "retry_attempts": 5,
    "offline_mode_enabled": true,
    "heartbeat_interval_minutes": 5,
    "auto_sync_on_start": true
  },
  
  "agent": {
    "device_name": "Raspberry Pi - Entrée Principale",
    "enable_gui": true,
    "enable_sound": true
  },
  
  "display": {
    "show_fps": true,
    "show_confidence": true
  },
  
  "performance": {
    "max_face_detection_size": 480,
    "image_quality": 80,
    "enable_gpu": false
  }
}
```

**Points clés** :
- `source_type: "ip"` → Utilise la Tapo C200 via RTSP
- `stream2` → Basse résolution (360p) pour économiser CPU
- `frame_skip: 5` → Analyse 1 frame sur 5 (optimisation Raspberry Pi)
- `cooldown_minutes: 1` → Évite les pointages répétés

---

## 📷 Configuration Tapo C200

### 1. Installation Initiale

1. **Télécharger l'app Tapo** (iOS/Android)
2. **Créer un compte TP-Link**
3. **Ajouter la caméra** :
   - Brancher la Tapo C200
   - Scanner le QR code avec l'app
   - Connecter au WiFi 2.4GHz de l'entreprise
   - Nommer : "Entrée Principale"

### 2. Configuration Réseau

**Dans l'app Tapo** :
```
Paramètres > Informations de l'appareil > Adresse IP
→ Noter l'IP (ex: 192.168.1.100)
```

**Sur le routeur** :
```
DHCP > Réservation d'adresse
→ Réserver 192.168.1.100 pour la MAC de la caméra
```

### 3. Activation RTSP

**Méthode 1 : Via l'app (Firmware récent)**
```
App Tapo > Sélectionner caméra
> Paramètres > Avancé > Caméra > RTSP
> Activer RTSP
> Créer utilisateur/mot de passe :
  - Utilisateur : admin
  - Mot de passe : MotDePasseSecurise123
```

**Méthode 2 : Via ONVIF (Si RTSP pas visible)**
```bash
pip install onvif-zeep
python3 -c "
from onvif import ONVIFCamera
cam = ONVIFCamera('192.168.1.100', 2020, 'admin', 'motdepasse')
print(cam.devicemgmt.GetDeviceInformation())
"
```

### 4. URL RTSP

**Format** :
```
rtsp://utilisateur:motdepasse@IP:554/streamX
```

**Streams disponibles** :
- `stream1` : 1080p (haute qualité) - **Déconseillé** sur Raspberry Pi
- `stream2` : 360p (basse qualité) - **Recommandé** pour VisionTrack

**Exemple complet** :
```
rtsp://admin:MotDePasseSecurise123@192.168.1.100:554/stream2
```

### 5. Test de Connexion

```bash
# Test avec FFmpeg
ffmpeg -i "rtsp://admin:pass@192.168.1.100:554/stream2" -frames:v 1 test.jpg

# Test avec VLC (sur PC)
vlc "rtsp://admin:pass@192.168.1.100:554/stream2"

# Test avec Python/OpenCV
python3 << EOF
import cv2
cap = cv2.VideoCapture("rtsp://admin:pass@192.168.1.100:554/stream2")
ret, frame = cap.read()
if ret:
    print("✅ Connexion RTSP réussie!")
    print(f"Résolution: {frame.shape[1]}x{frame.shape[0]}")
else:
    print("❌ Échec connexion RTSP")
cap.release()
EOF
```

---

## 🚀 Installation Complète

### Étape 1 : Préparer Raspberry Pi

```bash
# Installer Raspberry Pi OS Lite (64-bit)
# Via Raspberry Pi Imager

# Premier démarrage
ssh pi@raspberrypi.local

# Mise à jour système
sudo apt update && sudo apt upgrade -y

# Configurer fuseau horaire
sudo timedatectl set-timezone Europe/Paris
```

### Étape 2 : Installer Dépendances

```bash
# Python et outils
sudo apt install -y python3 python3-pip python3-venv git

# OpenCV et bibliothèques
sudo apt install -y libopencv-dev python3-opencv
sudo apt install -y libatlas-base-dev libhdf5-dev
sudo apt install -y libjpeg-dev libtiff5-dev libpng-dev
sudo apt install -y libavcodec-dev libavformat-dev libswscale-dev

# FFmpeg pour RTSP
sudo apt install -y ffmpeg
```

### Étape 3 : Installer VisionTrack Agent

```bash
# Créer le répertoire
cd /home/pi
mkdir visiontrack
cd visiontrack

# Télécharger le code (adapter selon votre méthode)
# Option 1: Git
git clone https://github.com/votre-repo/visiontrack-agent.git local_agent

# Option 2: SCP depuis votre PC
# scp -r /chemin/local/local_agent pi@raspberrypi.local:/home/pi/visiontrack/

cd local_agent

# Créer environnement virtuel
python3 -m venv venv
source venv/bin/activate

# Installer dépendances
pip install --upgrade pip
pip install -r requirements.txt
```

### Étape 4 : Configurer

```bash
# Éditer settings.json
nano settings.json

# Coller la configuration (voir section ci-dessus)
# Remplacer:
# - api_key par votre vraie clé
# - ip_url avec l'IP de votre Tapo C200
# - mot de passe RTSP
```

### Étape 5 : Service Systemd (Démarrage Auto)

```bash
# Créer le service
sudo nano /etc/systemd/system/visiontrack.service
```

Contenu :
```ini
[Unit]
Description=VisionTrack Local Agent
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/visiontrack/local_agent
ExecStart=/home/pi/visiontrack/local_agent/venv/bin/python main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

```bash
# Activer et démarrer
sudo systemctl daemon-reload
sudo systemctl enable visiontrack
sudo systemctl start visiontrack

# Vérifier
sudo systemctl status visiontrack

# Voir logs en temps réel
sudo journalctl -u visiontrack -f
```

---

## 📊 Fonctionnalités Actives

### ✅ Type de Pointage Automatique

Le système détermine automatiquement si c'est une **ENTRÉE** ou **SORTIE** :

| Situation | Type Déterminé |
|-----------|----------------|
| Première détection du jour | **ENTRÉE** |
| Dernier pointage = ENTRÉE | **SORTIE** |
| Dernier pointage = SORTIE | **ENTRÉE** |
| Dernier pointage > 12h | **ENTRÉE** (nouvelle journée) |

**Avantages** :
- ✅ Pas besoin de bouton ENTRÉE/SORTIE
- ✅ Logique intelligente basée sur l'historique
- ✅ Fonctionne même en mode offline (type déterminé à la resync)

### ✅ Mode Offline Complet

- Stockage local des pointages en cas de perte de connexion
- Resynchronisation automatique quand le cloud redevient accessible
- Déduplication via `offline_id` (pas de doublons)

### ✅ Reconnaissance Faciale Optimisée

- DeepFace Facenet (128 dimensions)
- Embeddings normalisés (distance euclidienne sur vecteurs unitaires)
- Seuil de confiance : 75%
- Cooldown : 1 minute entre deux pointages du même employé

### ✅ Dashboard Web Complet

- Vue des statistiques en temps réel
- Gestion des employés (CRUD avec photo)
- Capture webcam intégrée
- Liste des pointages avec filtres
- Configuration horaires de travail
- Multi-entreprises (SaaS)

---

## 🔒 Sécurité

### Réseau

**Isolation caméra** (recommandé) :
```
VLAN Caméras : 192.168.10.0/24
VLAN Bureaux : 192.168.1.0/24
Raspberry Pi : Interface bridge entre les deux
```

**Firewall Raspberry Pi** :
```bash
sudo apt install ufw
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from 192.168.1.0/24 to any port 22  # SSH local uniquement
sudo ufw enable
```

### Mots de Passe

- ✅ Changer le mot de passe par défaut de la Tapo C200
- ✅ Utiliser un mot de passe fort pour RTSP (12+ caractères)
- ✅ Stocker la clé API dans `settings.json` (pas dans le code)
- ✅ Permissions restrictives : `chmod 600 settings.json`

### HTTPS

- ✅ Utiliser HTTPS pour le Cloud Portal (Let's Encrypt gratuit)
- ✅ Certificat SSL sur le serveur Django

---

## ⚡ Optimisations Performance

### Raspberry Pi

**CPU** :
- `frame_skip: 5` → Analyse 1 frame sur 5
- `max_face_detection_size: 480` → Réduire résolution de traitement
- Utiliser `stream2` (360p) au lieu de `stream1` (1080p)

**Mémoire** :
```bash
# Augmenter swap (si < 4GB RAM)
sudo dphys-swapfile swapoff
sudo nano /etc/dphys-swapfile
# CONF_SWAPSIZE=512
sudo dphys-swapfile setup
sudo dphys-swapfile swapon
```

**Température** :
```bash
# Surveiller
vcgencmd measure_temp

# Ne pas dépasser 80°C
# → Utiliser un boîtier avec ventilateur
```

### Tapo C200

**Résolution** :
- `stream2` (360p) : **Recommandé** pour VisionTrack
- `stream1` (1080p) : Inutile et surcharge le Raspberry Pi

**Position** :
- Hauteur : 2m du sol
- Distance : 1.5-3m de la zone de passage
- Éviter contre-jour (fenêtre derrière)

---

## 📞 Commandes Utiles

### Logs

```bash
# Logs en temps réel
sudo journalctl -u visiontrack -f

# Logs des 100 dernières lignes
sudo journalctl -u visiontrack -n 100

# Logs d'aujourd'hui
sudo journalctl -u visiontrack --since today
```

### Service

```bash
# Statut
sudo systemctl status visiontrack

# Démarrer
sudo systemctl start visiontrack

# Arrêter
sudo systemctl stop visiontrack

# Redémarrer
sudo systemctl restart visiontrack

# Désactiver au démarrage
sudo systemctl disable visiontrack
```

### Monitoring

```bash
# CPU + Mémoire + Température
htop

# Température seule
watch -n 1 vcgencmd measure_temp

# Réseau (trafic RTSP)
sudo iftop
```

### Test RTSP

```bash
# Capture une frame
ffmpeg -i "rtsp://admin:pass@192.168.1.100:554/stream2" -frames:v 1 test.jpg

# Voir la frame
feh test.jpg  # Ou scp vers votre PC
```

---

## 🐛 Dépannage

### Caméra ne se connecte pas

```bash
# Ping caméra
ping 192.168.1.100

# Test port RTSP
telnet 192.168.1.100 554

# Vérifier URL RTSP
ffmpeg -rtsp_transport tcp -i "rtsp://admin:pass@192.168.1.100:554/stream2" -frames:v 1 test.jpg
```

### CPU à 100%

```bash
# Identifier processus
htop

# Augmenter frame_skip dans settings.json
# Passer de 5 à 10 ou 15

# Utiliser stream2 (360p) au lieu de stream1
```

### Service ne démarre pas

```bash
# Logs détaillés
sudo journalctl -u visiontrack -n 100

# Tester manuellement
cd /home/pi/visiontrack/local_agent
source venv/bin/activate
python main.py
```

### Embeddings non reconnus

```bash
# Vérifier la synchronisation
# Dans les logs, chercher:
# "✅ X employés synchronisés"

# Forcer resync
sudo systemctl restart visiontrack
```

---

## 📈 Prochaines Étapes

### Fonctionnalités à Implémenter

1. ✅ **Type automatique ENTRÉE/SORTIE** (FAIT)
2. ⏳ **Système d'auto-registration** (entreprises peuvent s'inscrire)
3. ⏳ **Rapports PDF/CSV** (export pointages)
4. ⏳ **Alertes email** (retards, absences)
5. ⏳ **Application mobile** (iOS/Android)

### Améliorations Matérielles

1. **Raspberry Pi 5** (sortie 2024) :
   - CPU plus rapide → Plus de FPS
   - GPU amélioré → Meilleure reconnaissance
   - Prix similaire (~90€)

2. **Google Coral USB Accelerator** (60€) :
   - Accélération IA par hardware
   - 10x plus rapide que Raspberry Pi seul
   - Compatible avec TensorFlow Lite

3. **Caméras IP multiples** :
   - 1 Raspberry Pi peut gérer 2-3 caméras Tapo C200
   - Configuration multi-points d'entrée

---

## 📚 Documentation

- [Guide Déploiement Raspberry Pi](DEPLOYMENT_RASPBERRY.md)
- [Documentation API v2](API_V2_DOCUMENTATION.md)
- [Architecture Cloud](ARCHITECTURE_CLOUD.md)
- [Setup Agent Local](SETUP_AGENT.md)

---

## 💬 Support

**Email** : support@visiontrack.com  
**Forum** : https://forum.visiontrack.com  
**GitHub** : https://github.com/visiontrack/issues

---

## 📄 Licence

VisionTrack © 2025 - Propriétaire
