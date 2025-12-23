#!/usr/bin/env python
"""
Script pour générer les embeddings des employés
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')
django.setup()

from companies.models import Employee

print("🔍 Recherche des employés...")
employees = Employee.objects.all()

if not employees.exists():
    print("❌ Aucun employé trouvé dans la base de données")
    print("\n📝 Ajoute un employé via l'admin:")
    print("   http://127.0.0.1:8000/admin/companies/employee/add/")
    exit(1)

for emp in employees:
    print(f"\n{'='*60}")
    print(f"👤 Employé: {emp.full_name} ({emp.employee_id})")
    print(f"   Entreprise: {emp.company.name}")
    print(f"   Actif: {'✅' if emp.is_active else '❌'}")
    print(f"   Photo: {'✅' if emp.photo else '❌'} {emp.photo}")
    print(f"   Embedding: {'✅' if emp.face_embedding else '❌'}")
    
    if not emp.is_active:
        print("   ⚠️  L'employé n'est pas actif - Activation...")
        emp.is_active = True
        emp.save()
        print("   ✅ Employé activé")
    
    if not emp.photo:
        print("   ❌ Pas de photo - Upload une photo dans l'admin!")
        continue
    
    if emp.face_embedding:
        print(f"   ℹ️  Embedding déjà généré ({len(emp.face_embedding)} dimensions)")
    else:
        print("   🔄 Génération de l'embedding...")
        try:
            emp.generate_embedding()
            print(f"   ✅ Embedding généré! ({len(emp.face_embedding)} dimensions)")
        except Exception as e:
            print(f"   ❌ Erreur: {e}")

print(f"\n{'='*60}")
print("\n✅ Terminé! Relance l'agent local pour synchroniser.")
