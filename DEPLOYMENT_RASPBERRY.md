# 🍓 Guide de Déploiement - Raspberry Pi 4 + Tapo C200

## 📋 Matériel Requis

### Raspberry Pi 4
- **Modèle**: Raspberry Pi 4 Model B (4GB RAM minimum)
- **Prix**: ~90€
- **Carte SD**: 32GB minimum (Classe 10)
- **Alimentation**: 5V 3A USB-C officielle
- **Boîtier**: Avec ventilateur pour éviter la surchauffe

### Caméra TP-Link Tapo C200
- **Modèle**: Tapo C200 Pan/Tilt WiFi Camera
- **Prix**: ~40€
- **Résolution**: 1080p Full HD
- **Connectivité**: WiFi 2.4GHz, RTSP
- **Angle**: 360° horizontal, 114° vertical

### Total Investissement: **130-180€** par point de contrôle

---

## 🔧 Installation Raspberry Pi

### 1. Préparation de la Carte SD

```bash
# Télécharger Raspberry Pi Imager
# https://www.raspberrypi.com/software/

# Installer Raspberry Pi OS Lite (64-bit)
# - Système: Raspberry Pi OS Lite (64-bit)
# - Configuration: Activer SSH, définir utilisateur/mot de passe
# - WiFi: Configurer si nécessaire
```

### 2. Premier Démarrage

```bash
# Se connecter via SSH
ssh pi@raspberrypi.local

# Mettre à jour le système
sudo apt update && sudo apt upgrade -y

# Configurer le fuseau horaire
sudo timedatectl set-timezone Europe/Paris

# Augmenter la mémoire swap (optionnel, utile pour DeepFace)
sudo dphys-swapfile swapoff
sudo nano /etc/dphys-swapfile
# Changer CONF_SWAPSIZE=100 en CONF_SWAPSIZE=512
sudo dphys-swapfile setup
sudo dphys-swapfile swapon
```

### 3. Installation des Dépendances

```bash
# Python et outils
sudo apt install -y python3 python3-pip python3-venv git

# OpenCV et dépendances système
sudo apt install -y libopencv-dev python3-opencv
sudo apt install -y libatlas-base-dev libhdf5-dev libhdf5-serial-dev
sudo apt install -y libjpeg-dev libtiff5-dev libpng-dev
sudo apt install -y libavcodec-dev libavformat-dev libswscale-dev libv4l-dev
sudo apt install -y libxvidcore-dev libx264-dev

# FFmpeg pour RTSP
sudo apt install -y ffmpeg
```

### 4. Installation de l'Agent VisionTrack

```bash
# Créer le répertoire de l'application
cd /home/pi
mkdir visiontrack
cd visiontrack

# Télécharger le code de l'agent
# (À adapter selon votre méthode de distribution)
git clone https://github.com/votre-repo/visiontrack-agent.git local_agent
# OU
scp -r /chemin/local/local_agent pi@raspberrypi.local:/home/pi/visiontrack/

cd local_agent

# Créer l'environnement virtuel
python3 -m venv venv
source venv/bin/activate

# Installer les dépendances
pip install --upgrade pip
pip install -r requirements.txt

# Optimisations pour Raspberry Pi
pip install --no-cache-dir tensorflow-lite
```

### 5. Configuration

```bash
# Éditer le fichier de configuration
nano settings.json
```

```json
{
  "company": {
    "api_key": "VOTRE_CLE_API_ICI",
    "cloud_url": "https://votre-domaine.com"
  },
  
  "camera": {
    "source_type": "ip",
    "ip_url": "rtsp://admin:motdepasse@192.168.1.100:554/stream1",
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
  
  "performance": {
    "max_face_detection_size": 640,
    "image_quality": 85,
    "enable_gpu": false
  }
}
```

### 6. Démarrage Automatique (systemd)

```bash
# Créer le service systemd
sudo nano /etc/systemd/system/visiontrack.service
```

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
# Activer et démarrer le service
sudo systemctl daemon-reload
sudo systemctl enable visiontrack
sudo systemctl start visiontrack

# Vérifier le statut
sudo systemctl status visiontrack

# Voir les logs
sudo journalctl -u visiontrack -f
```

---

## 📷 Configuration Tapo C200

### 1. Configuration Initiale

1. **Installation de l'app Tapo**
   - Télécharger l'app "TP-Link Tapo" (iOS/Android)
   - Créer un compte TP-Link

2. **Ajout de la caméra**
   - Brancher la Tapo C200
   - Suivre l'assistant dans l'app
   - Connecter au WiFi 2.4GHz de l'entreprise
   - Nommer la caméra (ex: "Entrée Principale")

3. **Configuration réseau**
   - Noter l'adresse IP locale (ex: 192.168.1.100)
   - **Important**: Réserver cette IP dans le routeur (DHCP statique)

### 2. Activation RTSP

La Tapo C200 supporte RTSP mais nécessite une configuration spéciale :

#### Méthode 1: Via l'app Tapo (Firmware récent)
```
1. Ouvrir l'app Tapo
2. Sélectionner la caméra
3. Paramètres > Avancé > Caméra > RTSP
4. Activer RTSP
5. Créer un utilisateur/mot de passe RTSP
   - Utilisateur: admin
   - Mot de passe: (votre mot de passe)
```

#### Méthode 2: Via onvif-gui (Si RTSP pas visible)
```bash
# Sur votre PC (pas le Raspberry Pi)
pip install onvif-zeep

# Script Python pour activer RTSP
python3 << EOF
from onvif import ONVIFCamera

cam = ONVIFCamera('192.168.1.100', 2020, 'admin', 'votre_mot_de_passe')
media_service = cam.create_media_service()
profiles = media_service.GetProfiles()

for profile in profiles:
    print(f"Profile: {profile.Name}")
    uri = media_service.GetStreamUri({
        'StreamSetup': {'Stream': 'RTP-Unicast', 'Transport': {'Protocol': 'RTSP'}},
        'ProfileToken': profile.token
    })
    print(f"RTSP URL: {uri.Uri}")
EOF
```

### 3. URL RTSP de la Tapo C200

Format général :
```
rtsp://utilisateur:motdepasse@IP:554/stream1
rtsp://utilisateur:motdepasse@IP:554/stream2
```

- **stream1**: 1080p (haute qualité) - Utiliser si bande passante suffisante
- **stream2**: 360p (basse qualité) - Recommandé pour économiser la bande passante

Exemple :
```
rtsp://admin:MyPassword123@192.168.1.100:554/stream2
```

### 4. Test de Connexion RTSP

```bash
# Sur le Raspberry Pi
# Test avec FFmpeg
ffmpeg -i "rtsp://admin:motdepasse@192.168.1.100:554/stream2" -frames:v 1 test.jpg

# Test avec VLC (sur PC)
vlc "rtsp://admin:motdepasse@192.168.1.100:554/stream2"

# Test avec Python/OpenCV
python3 << EOF
import cv2
cap = cv2.VideoCapture("rtsp://admin:motdepasse@192.168.1.100:554/stream2")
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

## 🔒 Sécurité Réseau

### 1. Isolation Réseau (Recommandé)

Créer un VLAN dédié pour les caméras :
```
- VLAN Caméras: 192.168.10.0/24
- VLAN Bureaux: 192.168.1.0/24
- Raspberry Pi: Pont entre les deux VLANs
```

### 2. Firewall Raspberry Pi

```bash
# Installer UFW (Uncomplicated Firewall)
sudo apt install ufw

# Règles de base
sudo ufw default deny incoming
sudo ufw default allow outgoing

# Autoriser SSH (depuis réseau local uniquement)
sudo ufw allow from 192.168.1.0/24 to any port 22

# Bloquer l'accès externe à la caméra
sudo ufw deny from any to 192.168.1.100

# Activer le firewall
sudo ufw enable
```

### 3. Mots de Passe Forts

```bash
# Changer le mot de passe par défaut de la Tapo C200
# Via l'app Tapo > Paramètres > Compte caméra

# Utiliser un gestionnaire de mots de passe pour stocker:
# - Mot de passe caméra
# - Clé API VisionTrack
# - Mot de passe Raspberry Pi
```

---

## ⚡ Optimisations Performance

### 1. Réduire la Charge CPU

**Dans settings.json** :
```json
{
  "recognition": {
    "frame_skip": 5,  // Analyser 1 frame sur 5 (au lieu de 3)
    "cooldown_minutes": 1  // Éviter les détections répétées
  },
  "performance": {
    "max_face_detection_size": 480,  // Réduire la résolution de traitement
    "image_quality": 80  // Compression des images capturées
  }
}
```

### 2. Utiliser stream2 (Basse Résolution)

Pour la reconnaissance faciale, 360p est suffisant :
```json
{
  "camera": {
    "ip_url": "rtsp://admin:pass@192.168.1.100:554/stream2"
  }
}
```

### 3. Overclocking Modéré (Optionnel)

```bash
sudo nano /boot/config.txt

# Ajouter:
over_voltage=2
arm_freq=1750
gpu_freq=600

# Redémarrer
sudo reboot

# Surveiller la température
vcgencmd measure_temp
# Ne pas dépasser 80°C en charge
```

### 4. Monitoring

```bash
# Script de monitoring
nano ~/monitor.sh
```

```bash
#!/bin/bash
while true; do
    clear
    echo "=== VisionTrack Monitoring ==="
    echo ""
    echo "Température CPU: $(vcgencmd measure_temp)"
    echo "Utilisation CPU:"
    top -bn1 | grep "Cpu(s)" | sed "s/.*, *\([0-9.]*\)%* id.*/\1/" | awk '{print 100 - $1"%"}'
    echo ""
    echo "Mémoire:"
    free -h
    echo ""
    echo "Statut Service:"
    systemctl status visiontrack --no-pager | head -n 5
    sleep 5
done
```

```bash
chmod +x ~/monitor.sh
# Exécuter: ./monitor.sh
```

---

## 🌐 Réseau et Connectivité

### 1. Configuration WiFi Stable

```bash
# Désactiver la mise en veille WiFi
sudo nano /etc/rc.local

# Ajouter avant "exit 0":
iwconfig wlan0 power off

# Redémarrer
sudo reboot
```

### 2. IP Statique Raspberry Pi

```bash
sudo nano /etc/dhcpcd.conf

# Ajouter:
interface wlan0
static ip_address=192.168.1.50/24
static routers=192.168.1.1
static domain_name_servers=192.168.1.1 8.8.8.8
```

### 3. Reconnexion Automatique Internet

```bash
# Script de vérification
sudo nano /usr/local/bin/check-network.sh
```

```bash
#!/bin/bash
if ! ping -c 1 8.8.8.8 &> /dev/null; then
    echo "$(date): Network down, restarting..."
    sudo systemctl restart networking
    sleep 10
    sudo systemctl restart visiontrack
fi
```

```bash
sudo chmod +x /usr/local/bin/check-network.sh

# Ajouter au cron (toutes les 5 minutes)
sudo crontab -e
# Ajouter:
*/5 * * * * /usr/local/bin/check-network.sh >> /var/log/network-check.log 2>&1
```

---

## 📦 Installation Client

### Script d'Installation Automatique

Créer un script pour simplifier l'installation chez les clients :

```bash
nano /home/pi/visiontrack/install.sh
```

```bash
#!/bin/bash
set -e

echo "🍓 Installation VisionTrack Agent"
echo "=================================="
echo ""

# Vérifier que le script est exécuté en tant que pi
if [ "$USER" != "pi" ]; then
    echo "❌ Exécuter ce script en tant qu'utilisateur 'pi'"
    exit 1
fi

# Demander les informations
read -p "Clé API VisionTrack: " API_KEY
read -p "URL Cloud (ex: https://visiontrack.com): " CLOUD_URL
read -p "Adresse IP caméra Tapo C200: " CAMERA_IP
read -p "Utilisateur caméra: " CAMERA_USER
read -sp "Mot de passe caméra: " CAMERA_PASS
echo ""

# Créer le fichier de configuration
cat > /home/pi/visiontrack/local_agent/settings.json << EOF
{
  "company": {
    "api_key": "$API_KEY",
    "cloud_url": "$CLOUD_URL"
  },
  "camera": {
    "source_type": "ip",
    "ip_url": "rtsp://$CAMERA_USER:$CAMERA_PASS@$CAMERA_IP:554/stream2",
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
  }
}
EOF

echo "✅ Configuration créée"

# Démarrer le service
echo "🚀 Démarrage du service..."
sudo systemctl restart visiontrack
sleep 3
sudo systemctl status visiontrack --no-pager

echo ""
echo "✅ Installation terminée!"
echo ""
echo "Commandes utiles:"
echo "  Voir les logs: sudo journalctl -u visiontrack -f"
echo "  Redémarrer: sudo systemctl restart visiontrack"
echo "  Arrêter: sudo systemctl stop visiontrack"
```

```bash
chmod +x /home/pi/visiontrack/install.sh
```

---

## 🔍 Dépannage

### Problème: Caméra ne se connecte pas

```bash
# Vérifier la connectivité réseau
ping 192.168.1.100

# Tester le port RTSP
telnet 192.168.1.100 554

# Vérifier avec FFmpeg
ffmpeg -rtsp_transport tcp -i "rtsp://admin:pass@192.168.1.100:554/stream2" -frames:v 1 test.jpg
```

### Problème: CPU à 100%

```bash
# Vérifier les processus
htop

# Augmenter frame_skip dans settings.json
# Passer de 3 à 5 ou 10

# Utiliser stream2 au lieu de stream1
```

### Problème: Service ne démarre pas

```bash
# Voir les logs détaillés
sudo journalctl -u visiontrack -n 100

# Tester manuellement
cd /home/pi/visiontrack/local_agent
source venv/bin/activate
python main.py
```

### Problème: Mémoire insuffisante

```bash
# Augmenter le swap
sudo dphys-swapfile swapoff
sudo nano /etc/dphys-swapfile
# CONF_SWAPSIZE=1024
sudo dphys-swapfile setup
sudo dphys-swapfile swapon
```

---

## 💰 Coût Total par Installation

| Composant | Prix Unitaire |
|-----------|--------------|
| Raspberry Pi 4 (4GB) | 90€ |
| Carte SD 32GB | 15€ |
| Alimentation USB-C | 10€ |
| Boîtier + ventilateur | 15€ |
| Tapo C200 | 40€ |
| **Total** | **170€** |

**Comparaison avec solutions traditionnelles** :
- Pointeuse biométrique classique : 1000-2500€
- **Économie : 830-2330€ par point de contrôle**
- **ROI : 5x à 15x**

---

## 📞 Support

Pour assistance technique :
- Documentation : https://visiontrack.com/docs
- Email : support@visiontrack.com
- Communauté : https://forum.visiontrack.com
