"""
Admin pour l'application Companies
"""
from django.contrib import admin
from .models import Company, Employee, Attendance, AttendanceReport, AgentDevice, Schedule


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['name', 'subscription_status', 'employee_count', 'is_active', 'created_at']
    list_filter = ['subscription_status', 'is_active']
    search_fields = ['name']
    readonly_fields = ['api_key', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Informations', {
            'fields': ('name', 'owner', 'subscription_status', 'max_employees', 'is_active')
        }),
        ('Sécurité', {
            'fields': ('api_key',),
            'description': '🔑 Clé API à fournir à l\'agent local'
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def employee_count(self, obj):
        return obj.employee_count
    employee_count.short_description = 'Employés'


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['employee_id', 'full_name', 'company', 'schedule', 'is_active', 'has_embedding', 'created_at']
    list_filter = ['company', 'is_active', 'schedule']
    search_fields = ['employee_id', 'full_name', 'email']
    readonly_fields = ['created_at', 'updated_at', 'embedding_generated_at', 'embedding_status']
    
    fieldsets = (
        ('Entreprise', {
            'fields': ('company',)
        }),
        ('Informations', {
            'fields': ('employee_id', 'full_name', 'email', 'phone', 'is_active')
        }),
        ('Emploi du temps', {
            'fields': ('schedule',)
        }),
        ('Photo et Reconnaissance', {
            'fields': ('photo', 'embedding_status', 'embedding_generated_at'),
            'description': '📸 L\'embedding sera généré automatiquement après upload de la photo'
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def has_embedding(self, obj):
        return obj.has_valid_embedding
    has_embedding.boolean = True
    has_embedding.short_description = 'Embedding'
    
    def embedding_status(self, obj):
        if obj.face_embedding:
            return f"✅ Généré ({len(obj.face_embedding)} dimensions)"
        return "❌ Pas d'embedding - Uploadez une photo"
    embedding_status.short_description = "Status Embedding"


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['employee', 'timestamp', 'attendance_type', 'status', 'confidence', 'source', 'is_synced']
    list_filter = ['attendance_type', 'status', 'source', 'timestamp']
    search_fields = ['employee__full_name', 'employee__employee_id']
    readonly_fields = ['created_at', 'synced_at']
    date_hierarchy = 'timestamp'
    
    fieldsets = (
        ('Employé', {
            'fields': ('employee',)
        }),
        ('Pointage', {
            'fields': ('timestamp', 'attendance_type', 'status', 'confidence')
        }),
        ('Métadonnées', {
            'fields': ('source', 'offline_id', 'synced_at')
        }),
        ('Dates', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def is_synced(self, obj):
        return obj.synced_at is not None
    is_synced.boolean = True
    is_synced.short_description = 'Synchronisé'


@admin.register(AttendanceReport)
class AttendanceReportAdmin(admin.ModelAdmin):
    list_display = ['company', 'report_type', 'start_date', 'end_date', 'total_attendances', 'generated_at']
    list_filter = ['report_type', 'generated_at']
    search_fields = ['company__name']
    readonly_fields = ['generated_at']
    date_hierarchy = 'generated_at'


@admin.register(AgentDevice)
class AgentDeviceAdmin(admin.ModelAdmin):
    list_display = ['device_name', 'company', 'camera_type', 'is_active', 'last_seen', 'registered_at']
    list_filter = ['company', 'camera_type', 'is_active']
    search_fields = ['device_name', 'device_id', 'ip_address']
    readonly_fields = ['device_id', 'registered_at', 'last_seen']
    
    fieldsets = (
        ('Entreprise', {
            'fields': ('company',)
        }),
        ('Appareil', {
            'fields': ('device_name', 'device_id', 'ip_address', 'camera_type')
        }),
        ('Statut', {
            'fields': ('is_active', 'last_seen', 'registered_at')
        }),
    )


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'start_time', 'end_time', 'workdays', 'employee_count', 'is_active']
    list_filter = ['company', 'is_active']
    search_fields = ['name']
    
    fieldsets = (
        ('Entreprise', {
            'fields': ('company',)
        }),
        ('Horaires', {
            'fields': ('name', 'start_time', 'end_time')
        }),
        ('Jours de travail', {
            'fields': ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')
        }),
        ('Statut', {
            'fields': ('is_active',)
        }),
    )
    
    def workdays(self, obj):
        days = []
        if obj.monday: days.append('Lun')
        if obj.tuesday: days.append('Mar')
        if obj.wednesday: days.append('Mer')
        if obj.thursday: days.append('Jeu')
        if obj.friday: days.append('Ven')
        if obj.saturday: days.append('Sam')
        if obj.sunday: days.append('Dim')
        return ', '.join(days) if days else 'Aucun'
    workdays.short_description = 'Jours'
    
    def employee_count(self, obj):
        return obj.employees.count()
    employee_count.short_description = 'Employés'
