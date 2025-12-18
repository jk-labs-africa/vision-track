"""
Vues Django pour VisionTrack
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, StreamingHttpResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.db.models import Q, Count
from django.utils import timezone
from datetime import datetime, timedelta
import json
import cv2

from .models import Employee, Schedule, Attendance, AttendanceReport
from .services import FaceEmbeddingService, AttendanceService
from vision.engine import get_engine_instance


# ==================== VUES PRINCIPALES ====================

def dashboard(request):
    """
    Page d'accueil avec statistiques en temps réel
    """
    # Statistiques du jour
    stats = AttendanceService.get_today_statistics()
    
    # Derniers pointages
    recent_attendances = Attendance.objects.select_related('employee').order_by('-timestamp')[:10]
    
    # Employés présents aujourd'hui
    today = timezone.now().date()
    present_today = Attendance.objects.filter(
        timestamp__date=today,
        attendance_type='ENTRÉE'
    ).values_list('employee_id', flat=True).distinct()
    
    employees_present = Employee.objects.filter(id__in=present_today)
    
    context = {
        'stats': stats,
        'recent_attendances': recent_attendances,
        'employees_present': employees_present,
        'page_title': 'Tableau de bord'
    }
    
    return render(request, 'dashboard.html', context)


def employees_list(request):
    """
    Liste des employés avec filtres
    """
    query = request.GET.get('q', '')
    
    employees = Employee.objects.all()
    
    if query:
        employees = employees.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(employee_id__icontains=query) |
            Q(email__icontains=query)
        )
    
    # Statistiques par employé
    for employee in employees:
        employee.total_attendances = employee.attendances.count()
        employee.late_count = employee.attendances.filter(status='RETARD').count()
    
    context = {
        'employees': employees,
        'query': query,
        'page_title': 'Employés'
    }
    
    return render(request, 'employees/list.html', context)


def employee_detail(request, employee_id):
    """
    Détails d'un employé
    """
    employee = get_object_or_404(Employee, id=employee_id)
    
    # Pointages récents
    recent_attendances = employee.attendances.order_by('-timestamp')[:20]
    
    # Horaires
    schedules = employee.schedules.filter(is_active=True).order_by('day_of_week', 'start_time')
    
    # Statistiques du mois
    today = timezone.now().date()
    month_start = today.replace(day=1)
    
    month_attendances = employee.attendances.filter(timestamp__date__gte=month_start)
    
    stats = {
        'total': month_attendances.count(),
        'on_time': month_attendances.filter(status='À L\'HEURE').count(),
        'late': month_attendances.filter(status='RETARD').count(),
        'early': month_attendances.filter(status='AVANCE').count(),
    }
    
    context = {
        'employee': employee,
        'recent_attendances': recent_attendances,
        'schedules': schedules,
        'stats': stats,
        'page_title': f'Employé: {employee.full_name}'
    }
    
    return render(request, 'employees/detail.html', context)


def employee_create(request):
    """
    Créer un nouvel employé
    """
    if request.method == 'POST':
        try:
            # Récupérer les données du formulaire
            employee_id = request.POST.get('employee_id')
            first_name = request.POST.get('first_name')
            last_name = request.POST.get('last_name')
            email = request.POST.get('email')
            phone = request.POST.get('phone', '')
            photo = request.FILES.get('photo_reference')
            
            # Créer l'employé
            employee = Employee.objects.create(
                employee_id=employee_id,
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=phone,
                photo_reference=photo
            )
            
            # Générer l'embedding
            if photo:
                service = FaceEmbeddingService()
                embedding = service.generate_embedding(employee.photo_reference.path)
                
                if embedding is not None:
                    employee.set_embedding_vector(embedding)
                    employee.save()
                    messages.success(request, f"Employé {employee.full_name} créé avec succès!")
                else:
                    messages.warning(request, "Employé créé mais l'embedding n'a pas pu être généré. Vérifiez la photo.")
            
            return redirect('employee_detail', employee_id=employee.id)
            
        except Exception as e:
            messages.error(request, f"Erreur lors de la création: {str(e)}")
    
    context = {
        'page_title': 'Nouvel employé'
    }
    return render(request, 'employees/create.html', context)


def attendances_list(request):
    """
    Liste des pointages avec filtres
    """
    # Filtres
    employee_id = request.GET.get('employee')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    attendance_type = request.GET.get('type')
    status = request.GET.get('status')
    
    attendances = Attendance.objects.select_related('employee').all()
    
    if employee_id:
        attendances = attendances.filter(employee_id=employee_id)
    
    if date_from:
        attendances = attendances.filter(timestamp__date__gte=date_from)
    
    if date_to:
        attendances = attendances.filter(timestamp__date__lte=date_to)
    
    if attendance_type:
        attendances = attendances.filter(attendance_type=attendance_type)
    
    if status:
        attendances = attendances.filter(status=status)
    
    attendances = attendances.order_by('-timestamp')[:100]
    
    # Liste des employés pour le filtre
    employees = Employee.objects.filter(is_active=True).order_by('last_name', 'first_name')
    
    context = {
        'attendances': attendances,
        'employees': employees,
        'filters': {
            'employee': employee_id,
            'date_from': date_from,
            'date_to': date_to,
            'type': attendance_type,
            'status': status,
        },
        'page_title': 'Pointages'
    }
    
    return render(request, 'attendances/list.html', context)


def camera_view(request):
    """
    Vue de la caméra en temps réel
    """
    context = {
        'page_title': 'Caméra en direct'
    }
    return render(request, 'camera/view.html', context)


# ==================== API ENDPOINTS ====================

@csrf_exempt
@require_http_methods(["POST"])
def api_register_attendance(request):
    """
    API pour enregistrer un pointage manuellement
    """
    try:
        data = json.loads(request.body)
        employee_id = data.get('employee_id')
        attendance_type = data.get('type', 'ENTRÉE')
        
        employee = get_object_or_404(Employee, id=employee_id)
        
        attendance = AttendanceService.register_attendance(
            employee=employee,
            attendance_type=attendance_type
        )
        
        if attendance:
            return JsonResponse({
                'success': True,
                'message': f'Pointage enregistré pour {employee.full_name}',
                'attendance_id': attendance.id
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'Cooldown actif, veuillez patienter'
            }, status=400)
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


def api_statistics(request):
    """
    API pour récupérer les statistiques
    """
    stats = AttendanceService.get_today_statistics()
    return JsonResponse(stats)


def api_start_camera(request):
    """
    API pour démarrer la reconnaissance vidéo
    """
    try:
        engine = get_engine_instance()
        
        # Callback pour les détections
        def on_detection(employee, confidence):
            # Enregistrer automatiquement le pointage
            AttendanceService.register_attendance(
                employee=employee,
                attendance_type='ENTRÉE',
                confidence=confidence
            )
        
        # Démarrer le flux (par défaut caméra 0)
        camera_source = request.GET.get('source', 0)
        try:
            camera_source = int(camera_source)
        except ValueError:
            pass  # C'est une URL, garder comme chaîne
        
        engine.start_camera_stream(camera_source=camera_source, callback=on_detection)
        
        return JsonResponse({
            'success': True,
            'message': 'Caméra démarrée'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


def api_stop_camera(request):
    """
    API pour arrêter la reconnaissance vidéo
    """
    try:
        engine = get_engine_instance()
        engine.stop_camera_stream()
        
        return JsonResponse({
            'success': True,
            'message': 'Caméra arrêtée'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


def video_feed(request):
    """
    Stream vidéo pour affichage en temps réel
    """
    def generate():
        engine = get_engine_instance()
        
        while True:
            frame = engine.get_current_frame()
            
            if frame is not None:
                # Encoder la frame en JPEG
                ret, buffer = cv2.imencode('.jpg', frame)
                
                if ret:
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
            # Petit délai
            import time
            time.sleep(0.05)
    
    return StreamingHttpResponse(
        generate(),
        content_type='multipart/x-mixed-replace; boundary=frame'
    )


def reports_view(request):
    """
    Vue des rapports
    """
    reports = AttendanceReport.objects.all().order_by('-generated_at')[:20]
    
    context = {
        'reports': reports,
        'page_title': 'Rapports'
    }
    
    return render(request, 'reports/list.html', context)
