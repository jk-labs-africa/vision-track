#!/bin/bash

# Script d'installation et de démarrage rapide de VisionTrack
# Usage: ./setup.sh

set -e

echo "🚀 Installation de VisionTrack"
echo "=============================="
echo ""

# Couleurs
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Vérifier Python
echo -e "${BLUE}[1/8]${NC} Vérification de Python..."
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 n'est pas installé${NC}"
    exit 1
fi
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo -e "${GREEN}✓${NC} Python $PYTHON_VERSION détecté"

# Vérifier PostgreSQL
echo -e "${BLUE}[2/8]${NC} Vérification de PostgreSQL..."
if ! command -v psql &> /dev/null; then
    echo -e "${RED}❌ PostgreSQL n'est pas installé${NC}"
    echo "   Installez-le avec: brew install postgresql (macOS)"
    exit 1
fi
echo -e "${GREEN}✓${NC} PostgreSQL détecté"

# Créer l'environnement virtuel
echo -e "${BLUE}[3/8]${NC} Création de l'environnement virtuel..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo -e "${GREEN}✓${NC} Environnement virtuel créé"
else
    echo -e "${GREEN}✓${NC} Environnement virtuel existant"
fi

# Activer l'environnement
echo -e "${BLUE}[4/8]${NC} Activation de l'environnement..."
source venv/bin/activate
echo -e "${GREEN}✓${NC} Environnement activé"

# Installer les dépendances
echo -e "${BLUE}[5/8]${NC} Installation des dépendances..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt > /dev/null 2>&1
echo -e "${GREEN}✓${NC} Dépendances installées"

# Configuration
echo -e "${BLUE}[6/8]${NC} Configuration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo -e "${GREEN}✓${NC} Fichier .env créé"
    echo -e "${RED}⚠️  N'oubliez pas de configurer .env avec vos paramètres${NC}"
else
    echo -e "${GREEN}✓${NC} Fichier .env existant"
fi

# Créer les dossiers media
mkdir -p media/references media/captures
echo -e "${GREEN}✓${NC} Dossiers media créés"

# Migrations
echo -e "${BLUE}[7/8]${NC} Application des migrations..."
python manage.py makemigrations > /dev/null 2>&1
python manage.py migrate > /dev/null 2>&1
echo -e "${GREEN}✓${NC} Migrations appliquées"

# Créer un superutilisateur
echo -e "${BLUE}[8/8]${NC} Configuration admin..."
echo ""
echo "Création du compte administrateur:"
python manage.py createsuperuser

echo ""
echo -e "${GREEN}════════════════════════════════════════${NC}"
echo -e "${GREEN}✓ Installation terminée avec succès!${NC}"
echo -e "${GREEN}════════════════════════════════════════${NC}"
echo ""
echo "Pour démarrer VisionTrack:"
echo -e "${BLUE}source venv/bin/activate${NC}"
echo -e "${BLUE}python manage.py runserver${NC}"
echo ""
echo "Puis ouvrez: http://127.0.0.1:8000"
echo ""
