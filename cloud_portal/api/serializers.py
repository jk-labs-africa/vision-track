import logging
from datetime import datetime, timedelta

from django.utils import timezone
from rest_framework import serializers

from companies.models import Absence, AgentDevice, Attendance, Company, Employee

logger = logging.getLogger(__name__)

# Batch sync is capped to avoid oversized payloads
BATCH_MAX_SIZE = 1000


class EmployeeSyncSerializer(serializers.ModelSerializer):
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = [
            "id",
            "employee_id",
            "full_name",
            "face_embedding",
            "photo_url",
            "is_active",
            "updated_at",
        ]

    def get_photo_url(self, obj):
        request = self.context.get("request")
        if obj.photo and request:
            return request.build_absolute_uri(obj.photo.url)
        return None


class AttendanceLogSerializer(serializers.ModelSerializer):
    employee_id = serializers.CharField(write_only=True)

    class Meta:
        model = Attendance
        fields = [
            "employee_id",
            "timestamp",
            "attendance_type",
            "status",
            "confidence",
            "source",
            "offline_id",
        ]

    def validate_employee_id(self, value):
        company = self.context["company"]
        if not Employee.objects.filter(
            company=company, employee_id=value, is_active=True
        ).exists():
            raise serializers.ValidationError(
                f"Employee {value} not found or inactive."
            )
        return value

    def validate_offline_id(self, value):
        if value and Attendance.objects.filter(offline_id=value).exists():
            raise serializers.ValidationError("Attendance already synced.")
        return value

    def create(self, validated_data):
        company = self.context["company"]
        employee_id = validated_data.pop("employee_id")
        employee = Employee.objects.get(company=company, employee_id=employee_id)

        attendance = Attendance.objects.create(employee=employee, **validated_data)

        # Detect lateness only on check-in events
        if attendance.attendance_type == "ENTREE" and employee.schedule:
            self._apply_lateness_status(attendance, employee.schedule)

        attendance.synced_at = timezone.now()
        attendance.save(update_fields=["status", "synced_at"])

        return attendance

    def _apply_lateness_status(self, attendance, schedule):
        arrival = datetime.combine(attendance.timestamp.date(), attendance.timestamp.time())
        expected = datetime.combine(attendance.timestamp.date(), schedule.start_time)
        delta_minutes = (arrival - expected).total_seconds() / 60

        if delta_minutes > 15:
            attendance.status = "RETARD"
            self._notify_late(attendance)
        elif delta_minutes < -30:
            attendance.status = "AVANCE"
        else:
            attendance.status = "NORMAL"

    @staticmethod
    def _notify_late(attendance):
        try:
            from dashboard.tasks import send_late_notification
            send_late_notification(attendance)
        except Exception as exc:
            logger.error("Late notification failed for %s: %s", attendance.employee.full_name, exc)


class AttendanceBatchSerializer(serializers.Serializer):
    attendances = AttendanceLogSerializer(many=True)

    def validate_attendances(self, value):
        if len(value) > BATCH_MAX_SIZE:
            raise serializers.ValidationError(
                f"Maximum {BATCH_MAX_SIZE} records per batch."
            )
        return value

    def create(self, validated_data):
        company = self.context["company"]
        created, errors = [], []

        for item in validated_data["attendances"]:
            serializer = AttendanceLogSerializer(
                data=item, context={"company": company}
            )
            if serializer.is_valid():
                try:
                    created.append(serializer.save())
                except Exception as exc:
                    errors.append({"data": item, "error": str(exc)})
            else:
                errors.append({"data": item, "error": serializer.errors})

        return {"created": len(created), "errors": errors}


class AgentDeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentDevice
        fields = [
            "id",
            "device_name",
            "device_id",
            "ip_address",
            "camera_type",
            "is_active",
            "last_seen",
            "registered_at",
        ]
        read_only_fields = ["id", "registered_at"]


class CompanyInfoSerializer(serializers.ModelSerializer):
    employee_count = serializers.IntegerField(read_only=True)
    can_add_employee = serializers.BooleanField(read_only=True)

    class Meta:
        model = Company
        fields = [
            "id",
            "name",
            "subscription_status",
            "max_employees",
            "employee_count",
            "can_add_employee",
            "is_active",
        ]
