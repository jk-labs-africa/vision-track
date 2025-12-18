"""
Interface d'administration Django pour VisionTrack
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import Employee, Schedule, Attendance, AttendanceReport


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['employee_id', 'full_name', 'email', 'is_active', 'has_embedding', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['employee_id', 'first_name', 'last_name', 'email']
    readonly_fields = ['created_at', 'updated_at', 'preview_photo']
    
    fieldsets = (
        ('Informations personnelles', {
            'fields': ('employee_id', 'first_name', 'last_name', 'email', 'phone')
        }),
        ('Photo et biométrie', {
            'fields': ('photo_reference', 'preview_photo', 'face_embedding')
        }),
        ('Statut', {
            'fields': ('is_active', 'created_at', 'updated_at')
        }),
    )
    
    def has_embedding(self, obj):
        """Indique si l'employé a un embedding généré"""
        return obj.face_embedding is not None
    has_embedding.boolean = True
    has_embedding.short_description = 'Embedding'
    
    def preview_photo(self, obj):
        """Affiche une prévisualisation de la photo"""
        if obj.photo_reference:
            return format_html(
                '<img src="{}" style="max-height: 200px; max-width: 200px;" />',
                obj.photo_reference.url
            )
        return "Aucune photo"
    preview_photo.short_description = 'Prévisualisation'


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ['employee', 'get_day_name', 'start_time', 'end_time', 'tolerance_minutes', 'is_active']
    list_filter = ['day_of_week', 'is_active']
    search_fields = ['employee__first_name', 'employee__last_name', 'employee__employee_id']
    
    def get_day_name(self, obj):
        """Retourne le nom du jour"""
        return dict(Schedule.DAYS_OF_WEEK)[obj.day_of_week]
    get_day_name.short_description = 'Jour'


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['employee', 'timestamp', 'attendance_type', 'status', 'confidence', 'delay_info']
    list_filter = ['attendance_type', 'status', 'timestamp']
    search_fields = ['employee__first_name', 'employee__last_name', 'employee__employee_id']
    readonly_fields = ['timestamp', 'preview_image']
    date_hierarchy = 'timestamp'
    
    fieldsets = (
        ('Informations de pointage', {
            'fields': ('employee', 'timestamp', 'attendance_type', 'status')
        }),
        ('Données de reconnaissance', {
            'fields': ('confidence', 'captured_image', 'preview_image')
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
    )
    
    def delay_info(self, obj):
        """Affiche l'information de retard/avance"""
        delay = obj.get_delay_minutes()
        if delay is None:
            return "Pas d'horaire"
        elif delay > 0:
            return f"+{delay} min"
        elif delay < 0:
            return f"{delay} min"
        return "À l'heure"
    delay_info.short_description = 'Écart'
    
    def preview_image(self, obj):
        """Affiche une prévisualisation de l'image capturée"""
        if obj.captured_image:
            return format_html(
                '<img src="{}" style="max-height: 200px; max-width: 200px;" />',
                obj.captured_image.url
            )
        return "Aucune image"
    preview_image.short_description = 'Image capturée'


@admin.register(AttendanceReport)
class AttendanceReportAdmin(admin.ModelAdmin):
    list_display = ['title', 'employee', 'start_date', 'end_date', 'total_days_worked', 'total_late', 'generated_at']
    list_filter = ['start_date', 'end_date', 'generated_at']
    search_fields = ['title', 'employee__first_name', 'employee__last_name']
    readonly_fields = ['generated_at']
    date_hierarchy = 'start_date'
