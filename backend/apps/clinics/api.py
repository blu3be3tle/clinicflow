from datetime import date

from django.db.models import Exists, OuterRef
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Appointment, AppointmentSlot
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
        raise PermissionDenied("Appointments are available only to patients and administrators.")

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        appointment = self.get_object()
        if appointment.status != Appointment.Status.BOOKED:
            return Response({"detail": "Only booked appointments can be cancelled."}, status=status.HTTP_400_BAD_REQUEST)
        appointment.status = Appointment.Status.CANCELLED
        appointment.save(update_fields=["status", "updated_at"])
        return Response(self.get_serializer(appointment).data)
