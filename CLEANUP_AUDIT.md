# 🗑️ AUDIT DU PROJET - Fichiers Obsolètes vs Utilisés

## ❌ ANCIEN SYSTÈME (Single-Tenant) - À SUPPRIMER

### Dossiers à supprimer :
- **`core/`** - Ancien système single-tenant (remplacé par `cloud_portal/companies/`)
- **`vision/`** - Ancien moteur de reconnaissance (remplacé par `local_agent/vision/`)
- **`visiontrack/`** - Ancienne config Django (remplacée par `cloud_portal/`)

### Fichiers à supprimer :
- **`manage.py`** (racine) - Ancien Django CLI (remplacé par `cloud_portal/manage.py`)
- **`requirements.txt`** (racine) - Anciennes dépendances (remplacé par `cloud_portal/requirements.txt`)
- **`Procfile`** - Ancien déploiement Heroku
- **`runtime.txt`** - Ancien runtime Python
- **`setup.sh`** - Ancien script d'installation
- **`start.sh`** - Ancien script de démarrage

### Templates à supprimer :
- **`templates/base.html`** - Ancien template (remplacé par `templates/cloud/base.html`)
- **`templates/dashboard.html`** - Ancien dashboard (remplacé par `templates/cloud/dashboard.html`)
- **`templates/attendances/`** - Anciens templates single-tenant
- **`templates/camera/`** - Ancienne page caméra single-tenant
- **`templates/employees/`** - Anciens templates employés
- **`templates/reports/`** - Anciens rapports

### Documentation obsolète :
- **`ARCHITECTURE.md`** - Ancienne architecture (remplacé par `ARCHITECTURE_CLOUD.md`)
- **`QUICKSTART.md`** - Ancien guide (remplacé par `cloud_portal/QUICKSTART.md`)
- **`DEPLOYMENT.md`** - Ancien guide de déploiement
- **`PROJECT_SUMMARY.md`** - Ancien résumé

---

## ✅ NOUVELLE ARCHITECTURE (SaaS) - À GARDER

### Dossiers actifs :
- **`cloud_portal/`** ✅ - Portail Cloud Django multi-tenant
- **`local_agent/`** ✅ - Agent local avec reconnaissance faciale
- **`media/`** ✅ - Stockage photos employés
- **`static/`** ✅ - Fichiers statiques CSS/JS
- **`templates/cloud/`** ✅ - Templates du portail SaaS

### Fichiers actifs :
- **`.env`** ✅ - Variables d'environnement
- **`.env.example`** ✅ - Template env
- **`.gitignore`** ✅ - Exclusions Git
- **`API_DOCUMENTATION.md`** ✅ - Doc API REST
- **`ARCHITECTURE_CLOUD.md`** ✅ - Architecture SaaS
- **`SETUP_AGENT.md`** ✅ - Guide agent local (30 pages)
- **`TEST_LOCAL.md`** ✅ - Guide de test
- **`VALIDATION_CHECKLIST.md`** ✅ - Checklist validation
- **`README.md`** ✅ - Documentation principale

---

## 🧹 COMMANDES DE NETTOYAGE

```bash
cd ~/Documents/personal_projects/visiontrack

# Supprimer les dossiers obsolètes
rm -rf core/
rm -rf vision/
rm -rf visiontrack/

# Supprimer les fichiers obsolètes
rm manage.py
rm requirements.txt
rm Procfile
rm runtime.txt
rm setup.sh
rm start.sh

# Supprimer les templates obsolètes
rm templates/base.html
rm templates/dashboard.html
rm -rf templates/attendances/
rm -rf templates/camera/
rm -rf templates/employees/
rm -rf templates/reports/

# Supprimer la doc obsolète
rm ARCHITECTURE.md
rm QUICKSTART.md
rm DEPLOYMENT.md
rm PROJECT_SUMMARY.md

# Vérifier ce qui reste
ls -la
```

---

## 📊 STRUCTURE FINALE PROPRE

```
visiontrack/
├── .env                          ✅ Config
├── .gitignore                    ✅ Git
├── README.md                     ✅ Doc principale
├── API_DOCUMENTATION.md          ✅ Doc API
├── ARCHITECTURE_CLOUD.md         ✅ Architecture
├── SETUP_AGENT.md                ✅ Guide agent
├── TEST_LOCAL.md                 ✅ Guide test
├── VALIDATION_CHECKLIST.md       ✅ Checklist
│
├── cloud_portal/                 ✅ PORTAIL CLOUD (Django SaaS)
│   ├── manage.py
│   ├── requirements.txt
│   ├── settings.py
│   ├── urls.py
│   ├── companies/                (Models multi-tenant)
│   └── api/                      (API REST)
│
├── local_agent/                  ✅ AGENT LOCAL (Reconnaissance)
│   ├── main.py
│   ├── requirements.txt
│   ├── settings.json
│   ├── vision/                   (Caméra + Face Engine)
│   └── sync/                     (Cloud API + Offline Queue)
│
├── media/                        ✅ Photos employés
├── static/                       ✅ CSS/JS
└── templates/
    └── cloud/                    ✅ Templates SaaS
        ├── base.html
        └── dashboard.html
```

---

## ⚠️ AVANT DE SUPPRIMER

**SAUVEGARDE :** Au cas où tu veux garder l'ancien code en référence :

```bash
# Créer une branche archive
git checkout -b archive/old-single-tenant
git add .
git commit -m "Archive: ancien système single-tenant avant nettoyage"
git push origin archive/old-single-tenant

# Retourner sur main
git checkout main
```

Ensuite tu peux supprimer en toute sécurité !
