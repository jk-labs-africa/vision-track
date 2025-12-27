"""
Serializers pour l'API de synchronisation Agent <-> Cloud
"""
from rest_framework import serializers
from companies.models import Company, Employee, Attendance, AgentDevice


class EmployeeSyncSerializer(serializers.ModelSerializer):
    """
    Serializer pour télécharger les employés sur l'agent
    """
    photo_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Employee
        fields = [
            'id',
            'employee_id',
            'full_name',
            'face_embedding',
            'photo_url',
            'is_active',
            'updated_at'
        ]
    
    def get_photo_url(self, obj):
        """Génère URL complète de la photo"""
        request = self.context.get('request')
        if obj.photo and request:
            return request.build_absolute_uri(obj.photo.url)
        return None


class AttendanceLogSerializer(serializers.ModelSerializer):
    """
    Serializer pour recevoir les pointages de l'agent
    """
    employee_id = serializers.CharField(write_only=True)
    
    class Meta:
        model = Attendance
        fields = [
            'employee_id',
            'timestamp',
            'attendance_type',
            'status',
            'confidence',
            'source',
            'offline_id'
        ]
    
    def validate_employee_id(self, value):
        """Valide que l'employé existe"""
        company = self.context['company']
        try:
            Employee.objects.get(
                company=company,
                employee_id=value,
                is_active=True
            )
        except Employee.DoesNotExist:
            raise serializers.ValidationError(
                f"Employee with ID {value} not found or inactive"
            )
        return value
    
    def validate_offline_id(self, value):
        """Évite les doublons de synchronisation"""
        if value and Attendance.objects.filter(offline_id=value).exists():
            raise serializers.ValidationError(
                "This attendance has already been synced"
            )
        return value
    
    def create(self, validated_data):
        """Crée le pointage avec détection automatique des retards"""
        company = self.context['company']
        employee_id = validated_data.pop('employee_id')
        
        employee = Employee.objects.get(
            company=company,
            employee_id=employee_id
        )
        
        # Créer le pointage
        attendance = Attendance.objects.create(
            employee=employee,
            **validated_data
        )
        
        # Détecter automatiquement les retards (seulement pour les ENTRÉES)
        if attendance.attendance_type == 'ENTRÉE':
            from companies.models import Schedule
            try:
                schedule = Schedule.objects.get(employee=employee)
                arrival_time = attendance.timestamp.time()
                expected_time = schedule.work_start_time
                
                # Calculer le retard en minutes
                from datetime import datetime, timedelta
                arrival_datetime = datetime.combine(attendance.timestamp.date(), arrival_time)
                expected_datetime = datetime.combine(attendance.timestamp.date(), expected_time)
                delay = (arrival_datetime - expected_datetime).total_seconds() / 60
                
                if delay > 0:  # En retard
                    if delay <= 15:
                        attendance.status = 'NORMAL'  # Tolérance de 15 min
                    else:
                        attendance.status = 'RETARD'
                        # Envoyer notification email (de manière asynchrone si possible)
                        try:
                            from dashboard.tasks import send_late_notification
                            send_late_notification(attendance)
                        except Exception as e:
                            import logging
                            logging.getLogger(__name__).error(f"❌ Erreur notification retard: {e}")
                elif delay < -30:  # Plus de 30 min d'avance
                    attendance.status = 'AVANCE'
                else:
                    attendance.status = 'NORMAL'
                
            except Schedule.DoesNotExist:
                # Pas d'horaire défini → statut normal
                attendance.status = 'NORMAL'
        
        # Marque comme synchronisé
        from django.utils import timezone
        attendance.synced_at = timezone.now()
        attendance.save()
        
        return attendance


class AttendanceBatchSerializer(serializers.Serializer):
    """
    Serializer pour synchronisation batch (mode offline)
    """
    attendances = AttendanceLogSerializer(many=True)
    
    def validate_attendances(self, value):
        """Limite le nombre de pointages par batch"""
        if len(value) > 1000:
            raise serializers.ValidationError(
                "Maximum 1000 attendances per batch"
            )
        return value
    
    def create(self, validated_data):
        """Crée tous les pointages en une transaction"""
        company = self.context['company']
        attendances_data = validated_data['attendances']
        
        created_attendances = []
        errors = []
        
        for data in attendances_data:
            serializer = AttendanceLogSerializer(
                data=data,
                context={'company': company}
            )
            
            if serializer.is_valid():
                try:
                    attendance = serializer.save()
                    created_attendances.append(attendance)
                except Exception as e:
                    errors.append({
                        'data': data,
                        'error': str(e)
                    })
            else:
                errors.append({
                    'data': data,
                    'error': serializer.errors
                })
        
        return {
            'created': len(created_attendances),
            'errors': errors
        }


class AgentDeviceSerializer(serializers.ModelSerializer):
    """
    Serializer pour enregistrer un agent local
    """
    class Meta:
        model = AgentDevice
        fields = [
            'id',
            'device_name',
            'device_id',
            'ip_address',
            'camera_type',
            'is_active',
            'last_seen',
            'registered_at'
        ]
        read_only_fields = ['id', 'registered_at']


class CompanyInfoSerializer(serializers.ModelSerializer):
    """
    Serializer pour informations de l'entreprise
    """
    employee_count = serializers.IntegerField(read_only=True)
    can_add_employee = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Company
        fields = [
            'id',
            'name',
            'subscription_status',
            'max_employees',
            'employee_count',
            'can_add_employee',
            'is_active'
        ]
