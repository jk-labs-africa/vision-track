"""
Vues API pour synchronisation Agent Local <-> Cloud
"""
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import UserRateThrottle
from django.utils import timezone
from django.db.models import Q

from .authentication import ApiKeyAuthentication
from .serializers import (
    EmployeeSyncSerializer,
    AttendanceLogSerializer,
    AttendanceBatchSerializer,
    AgentDeviceSerializer,
    CompanyInfoSerializer
)
from cloud_portal.companies.models import Employee, Attendance, AgentDevice


class AgentRateThrottle(UserRateThrottle):
    """Rate limiting pour protéger l'API"""
    rate = '100/minute'


@api_view(['GET'])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([AgentRateThrottle])
def sync_employees(request):
    """
    GET /api/v1/sync/employees/
    
    Télécharge la liste des employés actifs avec leurs embeddings
    """
    company = request.auth  # Company object from authentication
    
    # Récupère uniquement les employés actifs avec embedding valide
    employees = Employee.objects.filter(
        company=company,
        is_active=True,
        face_embedding__isnull=False
    ).select_related('company')
    
    serializer = EmployeeSyncSerializer(
        employees,
        many=True,
        context={'request': request}
    )
    
    return Response({
        'success': True,
        'company': {
            'id': str(company.id),
            'name': company.name
        },
        'employees': serializer.data,
        'total': employees.count(),
        'last_sync': timezone.now().isoformat()
    })


@api_view(['POST'])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([AgentRateThrottle])
def log_attendance(request):
    """
    POST /api/v1/log/attendance/
    
    Enregistre un pointage unique
    
    Body: {
        "employee_id": "EMP001",
        "timestamp": "2025-12-23T08:15:30",
        "type": "ENTRÉE",
        "confidence": 0.87,
        "offline_id": "uuid-local"
    }
    """
    company = request.auth
    
    serializer = AttendanceLogSerializer(
        data=request.data,
        context={'company': company}
    )
    
    if serializer.is_valid():
        attendance = serializer.save()
        
        return Response({
            'success': True,
            'attendance_id': str(attendance.id),
            'employee': attendance.employee.full_name,
            'timestamp': attendance.timestamp.isoformat(),
            'message': f'Pointage enregistré pour {attendance.employee.full_name}'
        }, status=status.HTTP_201_CREATED)
    
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([AgentRateThrottle])
def sync_batch(request):
    """
    POST /api/v1/sync/batch/
    
    Synchronise plusieurs pointages en batch (mode offline)
    
    Body: {
        "attendances": [
            {...}, {...}, {...}
        ]
    }
    """
    company = request.auth
    
    serializer = AttendanceBatchSerializer(
        data=request.data,
        context={'company': company}
    )
    
    if serializer.is_valid():
        result = serializer.save()
        
        return Response({
            'success': True,
            'created': result['created'],
            'errors': result['errors'],
            'message': f"{result['created']} pointages synchronisés"
        }, status=status.HTTP_201_CREATED)
    
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
def register_agent(request):
    """
    POST /api/v1/agent/register/
    
    Enregistre un nouvel agent local
    
    Body: {
        "device_name": "PC-Reception",
        "device_id": "uuid-device",
        "ip_address": "192.168.1.50",
        "camera_type": "IP"
    }
    """
    company = request.auth
    
    # Mise à jour ou création de l'agent
    device_id = request.data.get('device_id')
    
    if device_id:
        agent, created = AgentDevice.objects.update_or_create(
            device_id=device_id,
            defaults={
                'company': company,
                'device_name': request.data.get('device_name', 'Agent Local'),
                'ip_address': request.data.get('ip_address'),
                'camera_type': request.data.get('camera_type', 'WEBCAM'),
                'last_seen': timezone.now(),
                'is_active': True
            }
        )
        
        serializer = AgentDeviceSerializer(agent)
        
        return Response({
            'success': True,
            'agent': serializer.data,
            'created': created,
            'message': 'Agent enregistré' if created else 'Agent mis à jour'
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
    
    return Response({
        'success': False,
        'message': 'device_id requis'
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
def agent_heartbeat(request):
    """
    POST /api/v1/agent/heartbeat/
    
    L'agent envoie un signal de vie toutes les X minutes
    
    Body: {
        "device_id": "uuid",
        "status": "online",
        "camera_connected": true
    }
    """
    company = request.auth
    device_id = request.data.get('device_id')
    
    if not device_id:
        return Response({
            'success': False,
            'message': 'device_id requis'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        agent = AgentDevice.objects.get(
            company=company,
            device_id=device_id
        )
        
        agent.last_seen = timezone.now()
        agent.is_active = True
        agent.save(update_fields=['last_seen', 'is_active'])
        
        return Response({
            'success': True,
            'message': 'Heartbeat reçu',
            'server_time': timezone.now().isoformat()
        })
    
    except AgentDevice.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Agent non enregistré. Appelez /api/agent/register/ d\'abord'
        }, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
def company_info(request):
    """
    GET /api/v1/company/info/
    
    Récupère les informations de l'entreprise
    """
    company = request.auth
    
    serializer = CompanyInfoSerializer(company)
    
    return Response({
        'success': True,
        'company': serializer.data
    })


@api_view(['GET'])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
def health_check(request):
    """
    GET /api/v1/health/
    
    Endpoint rapide pour tester la connexion
    """
    company = request.auth
    
    return Response({
        'success': True,
        'status': 'online',
        'company': company.name,
        'server_time': timezone.now().isoformat()
    })
