#!/bin/bash

# Script de démarrage rapide de VisionTrack
# Usage: ./start.sh

# Activer l'environnement virtuel
source venv/bin/activate

# Lancer le serveur
echo "🚀 Démarrage de VisionTrack..."
echo ""
echo "Serveur accessible sur: http://127.0.0.1:8000"
echo "Admin accessible sur: http://127.0.0.1:8000/admin"
echo ""
echo "Appuyez sur Ctrl+C pour arrêter le serveur"
echo ""

python manage.py runserver
