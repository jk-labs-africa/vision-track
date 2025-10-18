import logging

from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from companies.models import Attendance, AgentDevice, Employee
from .authentication import ApiKeyAuthentication
from .serializers import (
    AgentDeviceSerializer,
    AttendanceBatchSerializer,
    AttendanceLogSerializer,
    CompanyInfoSerializer,
    EmployeeSyncSerializer,
)

logger = logging.getLogger(__name__)


class AgentRateThrottle(UserRateThrottle):
    rate = "100/minute"


# ── Employee sync ──────────────────────────────────────────────────────────────

@api_view(["GET"])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([AgentRateThrottle])
def sync_employees(request):
    """Return active employees with valid face embeddings for the requesting company."""
    company = request.auth

    employees = Employee.objects.filter(
        company=company, is_active=True, face_embedding__isnull=False
    ).select_related("company")

    serializer = EmployeeSyncSerializer(
        employees, many=True, context={"request": request}
    )

    return Response(
        {
            "success": True,
            "company": {"id": str(company.id), "name": company.name},
            "employees": serializer.data,
            "total": employees.count(),
            "last_sync": timezone.now().isoformat(),
        }
    )


# ── Attendance logging ─────────────────────────────────────────────────────────

@api_view(["POST"])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([AgentRateThrottle])
def log_attendance(request):
    """Record a single attendance event.

    If ``type`` is omitted the server auto-determines ENTREE or SORTIE
    based on the employee's last recorded event.
    """
    company = request.auth
    data = request.data.copy()

    # Auto-determine attendance type when not explicitly provided
    if not data.get("type"):
        try:
            employee = Employee.objects.get(
                company=company, employee_id=data.get("employee_id")
            )
            data["type"] = Attendance.get_next_type(employee)
        except Employee.DoesNotExist:
            pass  # serializer validation will surface the error

    serializer = AttendanceLogSerializer(data=data, context={"company": company})

    if serializer.is_valid():
        attendance = serializer.save()
        return Response(
            {
                "success": True,
                "attendance_id": str(attendance.id),
                "employee": attendance.employee.full_name,
                "timestamp": attendance.timestamp.isoformat(),
            },
            status=status.HTTP_201_CREATED,
        )

    return Response(
        {"success": False, "errors": serializer.errors},
        status=status.HTTP_400_BAD_REQUEST,
    )


@api_view(["POST"])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([AgentRateThrottle])
def sync_batch(request):
    """Sync multiple attendance records in a single request (offline mode)."""
    company = request.auth
    serializer = AttendanceBatchSerializer(
        data=request.data, context={"company": company}
    )

    if serializer.is_valid():
        result = serializer.save()
        return Response(
            {
                "success": True,
                "created": result["created"],
                "errors": result["errors"],
            },
            status=status.HTTP_201_CREATED,
        )

    return Response(
        {"success": False, "errors": serializer.errors},
        status=status.HTTP_400_BAD_REQUEST,
    )


# ── Agent management ───────────────────────────────────────────────────────────

@api_view(["POST"])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
def register_agent(request):
    """Register or update a local agent device."""
    company = request.auth
    device_id = request.data.get("device_id")

    if not device_id:
        return Response(
            {"success": False, "message": "device_id is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    agent, created = AgentDevice.objects.update_or_create(
        device_id=device_id,
        defaults={
            "company": company,
            "device_name": request.data.get("device_name", "Local Agent"),
            "ip_address": request.data.get("ip_address"),
            "camera_type": request.data.get("camera_type", "WEBCAM"),
            "last_seen": timezone.now(),
            "is_active": True,
        },
    )

    serializer = AgentDeviceSerializer(agent)
    return Response(
        {"success": True, "agent": serializer.data, "created": created},
        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
    )


@api_view(["POST"])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
def agent_heartbeat(request):
    """Update the last-seen timestamp for a registered agent."""
    company = request.auth
    device_id = request.data.get("device_id")

    if not device_id:
        return Response(
            {"success": False, "message": "device_id is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        agent = AgentDevice.objects.get(company=company, device_id=device_id)
        agent.last_seen = timezone.now()
        agent.is_active = True
        agent.save(update_fields=["last_seen", "is_active"])
        return Response({"success": True, "server_time": timezone.now().isoformat()})

    except AgentDevice.DoesNotExist:
        return Response(
            {"success": False, "message": "Agent not found. Call /api/agent/register/ first."},
            status=status.HTTP_404_NOT_FOUND,
        )


# ── Utility endpoints ──────────────────────────────────────────────────────────

@api_view(["GET"])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
def next_attendance_type(request):
    """Return the expected next attendance type for a given employee."""
    company = request.auth
    employee_id = request.GET.get("employee_id")

    if not employee_id:
        return Response(
            {"success": False, "message": "employee_id query param is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        employee = Employee.objects.get(company=company, employee_id=employee_id)
    except Employee.DoesNotExist:
        return Response(
            {"success": False, "message": f"Employee {employee_id} not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    next_type = Attendance.get_next_type(employee)
    last = Attendance.objects.filter(employee=employee).order_by("-timestamp").first()

    return Response(
        {
            "success": True,
            "employee_id": employee.employee_id,
            "employee_name": employee.full_name,
            "next_type": next_type,
            "last_attendance": (
                {"type": last.attendance_type, "timestamp": last.timestamp.isoformat()}
                if last
                else None
            ),
        }
    )


@api_view(["GET"])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
def company_info(request):
    """Return company metadata for the authenticated API key."""
    serializer = CompanyInfoSerializer(request.auth)
    return Response({"success": True, "company": serializer.data})


@api_view(["GET"])
@authentication_classes([ApiKeyAuthentication])
@permission_classes([IsAuthenticated])
def health_check(request):
    """Lightweight connectivity check for agents."""
    return Response(
        {
            "success": True,
            "status": "online",
            "company": request.auth.name,
            "server_time": timezone.now().isoformat(),
        }
    )
