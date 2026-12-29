from datetime import date
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from django.db.models import Exists, OuterRef
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Appointment, AppointmentSlot, QueueCounter, QueueEntry, StaffBranchAssignment
from .serializers import AppointmentSerializer, AppointmentSlotSerializer


class AppointmentSlotViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = AppointmentSlotSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        booked = Appointment.objects.filter(slot_id=OuterRef("pk"), status=Appointment.Status.BOOKED)
        queryset = AppointmentSlot.objects.filter(is_available=True).annotate(is_booked=Exists(booked)).filter(is_booked=False)
        for field in ("branch", "doctor"):
            value = self.request.query_params.get(field)
            if value:
                queryset = queryset.filter(**{f"{field}_id": value})
        day = self.request.query_params.get("date")
        if day:
            try:
                date.fromisoformat(day)
            except ValueError:
                from rest_framework.exceptions import ValidationError
                raise ValidationError({"date": "Use YYYY-MM-DD."}) from None
            queryset = queryset.filter(start_at__date=day)
        return queryset.select_related("doctor__user", "branch")


class AppointmentViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Appointment.objects.select_related("patient__user", "slot__doctor__user", "slot__branch")
        if user.role == user.Role.ADMIN or user.is_superuser:
            return queryset
        if user.role == user.Role.PATIENT:
            return queryset.filter(patient__user=user)
        if user.role == user.Role.DOCTOR:
            return queryset.filter(slot__doctor__user=user)
        if user.role == user.Role.RECEPTIONIST:
            return queryset.filter(slot__branch__staff_assignments__user=user)
        raise PermissionDenied("Appointments are available only to patients and administrators.")

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        self.get_object()  # Preserve role-scoped object permissions before locking the base row.
        with transaction.atomic():
            appointment = get_object_or_404(Appointment.objects.select_for_update(), pk=pk)
            if appointment.status != Appointment.Status.BOOKED:
                return Response({"detail": "Only booked appointments can be cancelled."}, status=status.HTTP_400_BAD_REQUEST)
            if QueueEntry.objects.filter(appointment=appointment).exists():
                return Response(
                    {"detail": "This appointment cannot be cancelled because the patient has already checked in."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            appointment.status = Appointment.Status.CANCELLED
            appointment.save(update_fields=["status", "updated_at"])
        return Response(self.get_serializer(appointment).data)

    @action(detail=True, methods=["post"])
    def check_in(self, request, pk=None):
        appointment = get_object_or_404(Appointment.objects.select_related("slot"), pk=pk, status=Appointment.Status.BOOKED)
        user = request.user
        if user.role == user.Role.RECEPTIONIST and not StaffBranchAssignment.objects.filter(user=user, branch=appointment.slot.branch).exists():
            raise PermissionDenied("You are not assigned to this branch.")
        if user.role not in (user.Role.ADMIN, user.Role.RECEPTIONIST) and not user.is_superuser:
            raise PermissionDenied("Only receptionists and administrators can check in patients.")
        try:
            with transaction.atomic():
                appointment = Appointment.objects.select_for_update().select_related("slot").get(pk=appointment.pk)
                if appointment.status != Appointment.Status.BOOKED:
                    return Response({"detail": "Appointment was cancelled before check-in."}, status=status.HTTP_409_CONFLICT)
                if hasattr(appointment, "queue_entry"):
                    return Response({"detail": "Appointment is already checked in."}, status=status.HTTP_409_CONFLICT)
                slot = appointment.slot
                queue_date = timezone.localtime(slot.start_at).date()
                counter, _ = QueueCounter.objects.get_or_create(doctor=slot.doctor, branch=slot.branch, queue_date=queue_date)
                counter = QueueCounter.objects.select_for_update().get(pk=counter.pk)
                serial = counter.next_serial
                counter.next_serial = serial + 1
                counter.save(update_fields=["next_serial"])
                entry = QueueEntry.objects.create(appointment=appointment, doctor=slot.doctor, branch=slot.branch, queue_date=queue_date, serial_number=serial)
        except IntegrityError:
            return Response({"detail": "Appointment is already checked in."}, status=status.HTTP_409_CONFLICT)
        return Response(QueueEntrySerializer(entry).data, status=status.HTTP_201_CREATED)


class QueueEntrySerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="appointment.patient.full_name", read_only=True)

    class Meta:
        model = QueueEntry
        fields = ["id", "appointment", "patient_name", "doctor", "branch", "queue_date", "serial_number", "status", "created_at", "updated_at"]


class QueueViewSet(viewsets.GenericViewSet):
    serializer_class = QueueEntrySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = QueueEntry.objects.select_related("appointment__patient", "doctor", "branch")
        if user.role == user.Role.ADMIN or user.is_superuser:
            return qs
        if user.role == user.Role.RECEPTIONIST:
            return qs.filter(branch__staff_assignments__user=user)
        if user.role == user.Role.DOCTOR:
            return qs.filter(doctor__user=user)
        if user.role == user.Role.PATIENT:
            return qs.filter(appointment__patient__user=user)
        return qs.none()

    def list(self, request):
        qs = self.get_queryset()
        for field in ("doctor", "branch", "queue_date"):
            if request.query_params.get(field):
                qs = qs.filter(**{f"{field}_id" if field != "queue_date" else field: request.query_params[field]})
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=False, methods=["post"])
    def call_next(self, request):
        doctor_id, branch_id = request.data.get("doctor"), request.data.get("branch")
        if request.user.role == request.user.Role.DOCTOR:
            doctor_id = request.user.doctor_profile.pk
        if request.user.role == request.user.Role.RECEPTIONIST and not StaffBranchAssignment.objects.filter(user=request.user, branch_id=branch_id).exists():
            raise PermissionDenied("You are not assigned to this branch.")
        if request.user.role not in (request.user.Role.ADMIN, request.user.Role.RECEPTIONIST, request.user.Role.DOCTOR) and not request.user.is_superuser:
            raise PermissionDenied("You cannot call queue patients.")
        today = request.data.get("date") or timezone.localdate()
        try:
            with transaction.atomic():
                entry = self.get_queryset().select_for_update(skip_locked=True).filter(doctor_id=doctor_id, branch_id=branch_id, queue_date=today, status=QueueEntry.Status.WAITING).order_by("serial_number").first()
                if not entry:
                    return Response({"detail": "No waiting patients."}, status=status.HTTP_404_NOT_FOUND)
                entry.status = QueueEntry.Status.CALLED
                entry.save(update_fields=["status", "updated_at"])
        except (TypeError, ValueError):
            return Response({"detail": "Invalid doctor, branch, or date."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(entry).data)

    def partial_update(self, request, pk=None):
        new_status = request.data.get("status")
        if request.user.role == request.user.Role.PATIENT or (request.user.role not in (request.user.Role.ADMIN, request.user.Role.RECEPTIONIST, request.user.Role.DOCTOR) and not request.user.is_superuser):
            raise PermissionDenied("You cannot update queue status.")
        valid_statuses = set(QueueEntry.Status.values)
        if new_status not in valid_statuses:
            return Response({"status": "Choose a valid queue status."}, status=status.HTTP_400_BAD_REQUEST)
        transitions = {
            QueueEntry.Status.WAITING: {QueueEntry.Status.CALLED, QueueEntry.Status.SKIPPED},
            QueueEntry.Status.CALLED: {QueueEntry.Status.IN_CONSULTATION, QueueEntry.Status.SKIPPED},
            QueueEntry.Status.IN_CONSULTATION: {QueueEntry.Status.COMPLETED},
            QueueEntry.Status.COMPLETED: set(),
            QueueEntry.Status.SKIPPED: set(),
        }
        with transaction.atomic():
            entry = get_object_or_404(self.get_queryset().select_for_update(), pk=pk)
            if new_status not in transitions[entry.status]:
                return Response(
                    {"status": f"Cannot transition queue status from {entry.status} to {new_status}."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            entry.status = new_status
            entry.save(update_fields=["status", "updated_at"])
        return Response(self.get_serializer(entry).data)

