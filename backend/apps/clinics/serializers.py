from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from .models import Appointment, AppointmentSlot, Branch, Patient, StaffBranchAssignment


class AppointmentSlotSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source="doctor.user.get_full_name", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True)

    class Meta:
        model = AppointmentSlot
        fields = ["id", "doctor", "doctor_name", "branch", "branch_name", "start_at", "end_at", "is_available"]


class AppointmentSerializer(serializers.ModelSerializer):
    slot_detail = AppointmentSlotSerializer(source="slot", read_only=True)
    patient = serializers.PrimaryKeyRelatedField(queryset=Patient.objects.all(), required=False, write_only=True)
    branch = serializers.PrimaryKeyRelatedField(queryset=Branch.objects.all(), required=False, write_only=True)

    class Meta:
        model = Appointment
        fields = ["id", "slot", "slot_detail", "patient", "branch", "status", "reason", "created_at", "updated_at"]
        read_only_fields = ["id", "status", "created_at", "updated_at"]

    def validate(self, attrs):
        user = self.context["request"].user
        if user.role == user.Role.DOCTOR:
            raise PermissionDenied("Doctor accounts cannot book appointments.")
        if user.role in (user.Role.ADMIN,) or user.is_superuser:
            if not attrs.get("patient") or not attrs.get("branch"):
                raise serializers.ValidationError({"patient": "Patient and branch are required for staff bookings."})
        elif user.role == user.Role.RECEPTIONIST:
            if not attrs.get("patient") or not attrs.get("branch"):
                raise serializers.ValidationError({"patient": "Patient and branch are required for staff bookings."})
            if not StaffBranchAssignment.objects.filter(user=user, branch=attrs["branch"]).exists():
                raise PermissionDenied("You are not assigned to the selected branch.")
        elif user.role != user.Role.PATIENT:
            raise PermissionDenied("This account cannot book appointments.")
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        selected_patient = validated_data.pop("patient", None)
        selected_branch = validated_data.pop("branch", None)
        try:
            with transaction.atomic():
                slot = AppointmentSlot.objects.select_for_update().get(pk=validated_data["slot"].pk)
                if selected_branch and slot.branch_id != selected_branch.id:
                    raise serializers.ValidationError({"branch": "The selected slot is not at this branch."})
                if user.role == user.Role.PATIENT:
                    patient = Patient.objects.get(user=user)
                else:
                    patient = selected_patient
                if not slot.is_available:
                    raise serializers.ValidationError({"slot": "This slot is unavailable."})
                if Appointment.objects.filter(slot=slot, status=Appointment.Status.BOOKED).exists():
                    raise serializers.ValidationError({"slot": "This slot is already booked."})
                return Appointment.objects.create(patient=patient, slot=slot, reason=validated_data.get("reason", ""))
        except Patient.DoesNotExist:
            raise serializers.ValidationError("Your account has no patient profile.") from None
        except AppointmentSlot.DoesNotExist:
            raise serializers.ValidationError({"slot": "The requested slot does not exist."}) from None
        except IntegrityError as exc:
            raise serializers.ValidationError({"slot": "This slot is already booked."}) from exc
