"""
Vues pour le dashboard client
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.db.models import Count, Q
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from datetime import timedelta

from companies.models import Company, Employee, Attendance, Schedule


@login_required
def dashboard_home(request):
    """Page d'accueil du dashboard"""
    try:
        company = request.user.companies.first()
    except AttributeError:
        company = None
    
    if not company:
        messages.error(request, "Aucune entreprise associée à votre compte")
        return redirect('dashboard:login')
    
    # Stats du jour
    today = timezone.now().date()
    stats = {
        'total_employees': Employee.objects.filter(company=company, is_active=True).count(),
        'present_today': Attendance.objects.filter(
            employee__company=company,
            timestamp__date=today,
            attendance_type='ENTRY'
        ).values('employee').distinct().count(),
        'total_attendance': Attendance.objects.filter(
            employee__company=company,
            timestamp__date=today
        ).count(),
        'active_agents': company.agents.filter(
            last_seen__gte=timezone.now() - timedelta(minutes=10)
        ).count()
    }
    
    # Dernières présences
    recent_attendance = Attendance.objects.filter(
        employee__company=company
    ).select_related('employee').order_by('-timestamp')[:10]
    
    context = {
        'company': company,
        'stats': stats,
        'recent_attendance': recent_attendance
    }
    
    return render(request, 'dashboard/home.html', context)


@login_required
def employees_list(request):
    """Liste des employés"""
    company = request.user.companies.first()
    
    employees = Employee.objects.filter(
        company=company
    ).select_related('schedule').order_by('full_name')
    
    schedules = Schedule.objects.filter(company=company)
    
    context = {
        'company': company,
        'employees': employees,
        'schedules': schedules
    }
    
    return render(request, 'dashboard/employees.html', context)


@login_required
@require_http_methods(["POST"])
def employee_create(request):
    """Créer un nouvel employé"""
    company = request.user.companies.first()
    
    try:
        # Récupération des données
        full_name = request.POST.get('full_name')
        employee_id = request.POST.get('employee_id')
        email = request.POST.get('email', '')
        phone = request.POST.get('phone', '')
        schedule_id = request.POST.get('schedule')
        photo = request.FILES.get('photo')
        
        # Validation
        if not full_name or not employee_id:
            messages.error(request, "Le nom et l'ID employé sont obligatoires")
            return redirect('dashboard:employees')
        
        # Vérifier doublon ID
        if Employee.objects.filter(company=company, employee_id=employee_id).exists():
            messages.error(request, f"L'ID employé {employee_id} existe déjà")
            return redirect('dashboard:employees')
        
        # Créer l'employé
        employee = Employee.objects.create(
            company=company,
            full_name=full_name,
            employee_id=employee_id,
            email=email,
            phone=phone,
            is_active=True
        )
        
        # Ajouter horaire si sélectionné
        if schedule_id:
            try:
                schedule = Schedule.objects.get(id=schedule_id, company=company)
                employee.schedule = schedule
            except Schedule.DoesNotExist:
                pass
        
        # Ajouter photo
        if photo:
            employee.photo = photo
        
        employee.save()
        
        messages.success(request, f"Employé {full_name} créé avec succès")
        
    except Exception as e:
        messages.error(request, f"Erreur lors de la création : {str(e)}")
    
    return redirect('dashboard:employees')


@login_required
@require_http_methods(["POST"])
def employee_update(request, employee_id):
    """Modifier un employé"""
    company = request.user.companies.first()
    employee = get_object_or_404(Employee, id=employee_id, company=company)
    
    try:
        employee.full_name = request.POST.get('full_name', employee.full_name)
        employee.email = request.POST.get('email', employee.email)
        employee.phone = request.POST.get('phone', employee.phone)
        
        schedule_id = request.POST.get('schedule')
        if schedule_id:
            try:
                schedule = Schedule.objects.get(id=schedule_id, company=company)
                employee.schedule = schedule
            except Schedule.DoesNotExist:
                employee.schedule = None
        
        # Nouvelle photo
        photo = request.FILES.get('photo')
        if photo:
            employee.photo = photo
        
        employee.save()
        
        messages.success(request, f"Employé {employee.full_name} modifié")
        
    except Exception as e:
        messages.error(request, f"Erreur : {str(e)}")
    
    return redirect('dashboard:employees')


@login_required
@require_http_methods(["POST"])
def employee_delete(request, employee_id):
    """Supprimer un employé"""
    company = request.user.companies.first()
    employee = get_object_or_404(Employee, id=employee_id, company=company)
    
    name = employee.full_name
    employee.delete()
    
    messages.success(request, f"Employé {name} supprimé")
    return redirect('dashboard:employees')


@login_required
@require_http_methods(["POST"])
def employee_toggle_status(request, employee_id):
    """Activer/Désactiver un employé"""
    company = request.user.companies.first()
    employee = get_object_or_404(Employee, id=employee_id, company=company)
    
    employee.is_active = not employee.is_active
    employee.save()
    
    status = "activé" if employee.is_active else "désactivé"
    messages.success(request, f"Employé {employee.full_name} {status}")
    
    return redirect('dashboard:employees')


@login_required
def attendance_list(request):
    """Liste des présences"""
    company = request.user.companies.first()
    
    # Filtres
    date_filter = request.GET.get('date', timezone.now().date().isoformat())
    employee_filter = request.GET.get('employee')
    
    attendance = Attendance.objects.filter(
        employee__company=company
    ).select_related('employee')
    
    if date_filter:
        attendance = attendance.filter(timestamp__date=date_filter)
    
    if employee_filter:
        attendance = attendance.filter(employee__id=employee_filter)
    
    attendance = attendance.order_by('-timestamp')
    
    context = {
        'company': company,
        'attendance_list': attendance,
        'employees': Employee.objects.filter(company=company, is_active=True),
        'date_filter': date_filter,
        'employee_filter': employee_filter
    }
    
    return render(request, 'dashboard/attendance.html', context)


@login_required
def schedules_list(request):
    """Liste des horaires"""
    company = request.user.companies.first()
    
    schedules = Schedule.objects.filter(company=company).order_by('name')
    
    context = {
        'company': company,
        'schedules': schedules
    }
    
    return render(request, 'dashboard/schedules.html', context)


@login_required
def settings_view(request):
    """Paramètres de l'entreprise"""
    company = request.user.companies.first()
    
    context = {
        'company': company
    }
    
    return render(request, 'dashboard/settings.html', context)


@login_required
def profile_view(request):
    """Profil utilisateur"""
    company = request.user.companies.first()
    
    context = {
        'company': company
    }
    
    return render(request, 'dashboard/profile.html', context)


def login_view(request):
    """Page de connexion"""
    if request.user.is_authenticated:
        return redirect('dashboard:home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, 'Connexion réussie')
            return redirect('dashboard:home')
        else:
            messages.error(request, 'Identifiants invalides')
    
    return render(request, 'dashboard/login.html')


@login_required
def logout_view(request):
    """Déconnexion"""
    logout(request)
    messages.success(request, 'Déconnexion réussie')
    return redirect('dashboard:login')


@login_required
def export_attendance_csv(request):
    """Export CSV des pointages"""
    from .exports import export_attendances_csv
    from datetime import datetime
    
    company = request.user.companies.first()
    if not company:
        messages.error(request, "Aucune entreprise associée")
        return redirect('dashboard:home')
    
    # Récupérer les filtres
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    employee_id = request.GET.get('employee')
    
    # Convertir les dates
    start_date = datetime.strptime(start_date, '%Y-%m-%d').date() if start_date else None
    end_date = datetime.strptime(end_date, '%Y-%m-%d').date() if end_date else None
    
    return export_attendances_csv(company, start_date, end_date, employee_id)


@login_required
def export_attendance_pdf(request):
    """Export PDF des pointages"""
    from .exports import export_attendances_pdf
    from datetime import datetime
    
    company = request.user.companies.first()
    if not company:
        messages.error(request, "Aucune entreprise associée")
        return redirect('dashboard:home')
    
    # Récupérer les filtres
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    employee_id = request.GET.get('employee')
    
    # Convertir les dates
    start_date = datetime.strptime(start_date, '%Y-%m-%d').date() if start_date else None
    end_date = datetime.strptime(end_date, '%Y-%m-%d').date() if end_date else None
    
    return export_attendances_pdf(company, start_date, end_date, employee_id)


@login_required
def absences_list(request):
    """Liste des absences avec filtres et statistiques"""
    from companies.models import Absence
    from django.core.paginator import Paginator
    from datetime import datetime
    
    company = request.user.companies.first()
    if not company:
        messages.error(request, "Aucune entreprise associée")
        return redirect('dashboard:home')
    
    # Récupérer tous les employés pour les filtres
    employees = Employee.objects.filter(company=company, is_active=True).order_by('full_name')
    
    # Construire la requête de base
    absences = Absence.objects.filter(
        employee__company=company
    ).select_related('employee').order_by('-date')
    
    # Appliquer les filtres
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    employee_id = request.GET.get('employee')
    status = request.GET.get('status')
    
    if start_date:
        start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
        absences = absences.filter(date__gte=start_date_obj)
    
    if end_date:
        end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
        absences = absences.filter(date__lte=end_date_obj)
    
    if employee_id:
        absences = absences.filter(employee_id=employee_id)
    
    if status:
        absences = absences.filter(status=status)
    
    # Calculer les statistiques
    total = absences.count()
    non_justifiees = absences.filter(status='ABSENT').count()
    conges = absences.filter(status='CONGE').count()
    maladies = absences.filter(status='MALADIE').count()
    
    stats = {
        'total': total,
        'non_justifiees': non_justifiees,
        'conges': conges,
        'maladies': maladies,
        'percent_non_justifiees': round(non_justifiees / total * 100, 1) if total > 0 else 0,
        'percent_conges': round(conges / total * 100, 1) if total > 0 else 0,
        'percent_maladies': round(maladies / total * 100, 1) if total > 0 else 0,
    }
    
    # Pagination
    paginator = Paginator(absences, 50)
    page_number = request.GET.get('page')
    absences_page = paginator.get_page(page_number)
    
    # Construire les paramètres de requête pour la pagination
    query_params = request.GET.copy()
    if 'page' in query_params:
        query_params.pop('page')
    query_params = query_params.urlencode()
    
    context = {
        'company': company,
        'absences': absences_page,
        'employees': employees,
        'stats': stats,
        'query_params': query_params,
    }
    
    return render(request, 'dashboard/absences.html', context)


@login_required
@require_http_methods(["POST"])
def justify_absence(request):
    """Justifier une absence"""
    from companies.models import Absence
    
    company = request.user.companies.first()
    if not company:
        messages.error(request, "Aucune entreprise associée")
        return redirect('dashboard:home')
    
    absence_id = request.POST.get('absence_id')
    status = request.POST.get('status')
    justification = request.POST.get('justification', '')
    
    try:
        absence = Absence.objects.get(
            id=absence_id,
            employee__company=company
        )
        
        absence.status = status
        absence.justification = justification
        absence.save(update_fields=['status', 'justification'])
        
        messages.success(request, f"Absence de {absence.employee.full_name} mise à jour")
    except Absence.DoesNotExist:
        messages.error(request, "Absence introuvable")
    
    return redirect('dashboard:absences')
