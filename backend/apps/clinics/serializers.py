from django.db import IntegrityError, transaction
from rest_framework import serializers

from .models import Appointment, AppointmentSlot, Patient


class AppointmentSlotSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source="doctor.user.get_full_name", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True)

    class Meta:
        model = AppointmentSlot
        fields = ["id", "doctor", "doctor_name", "branch", "branch_name", "start_at", "end_at", "is_available"]


class AppointmentSerializer(serializers.ModelSerializer):
    slot_detail = AppointmentSlotSerializer(source="slot", read_only=True)

    class Meta:
        model = Appointment
        fields = ["id", "slot", "slot_detail", "status", "reason", "created_at", "updated_at"]
        read_only_fields = ["id", "status", "created_at", "updated_at"]

    def create(self, validated_data):
        user = self.context["request"].user
        if user.role != user.Role.PATIENT:
            raise serializers.ValidationError("Only patient accounts can book appointments.")
        try:
            with transaction.atomic():
                slot = AppointmentSlot.objects.select_for_update().get(pk=validated_data["slot"].pk)
                if not slot.is_available:
                    raise serializers.ValidationError({"slot": "This slot is unavailable."})
                if Appointment.objects.filter(slot=slot, status=Appointment.Status.BOOKED).exists():
                    raise serializers.ValidationError({"slot": "This slot is already booked."})
                patient = Patient.objects.get(user=user)
                return Appointment.objects.create(patient=patient, slot=slot, reason=validated_data.get("reason", ""))
        except Patient.DoesNotExist:
            raise serializers.ValidationError("Your account has no patient profile.") from None
        except AppointmentSlot.DoesNotExist:
            raise serializers.ValidationError({"slot": "The requested slot does not exist."}) from None
        except IntegrityError as exc:
            raise serializers.ValidationError({"slot": "This slot is already booked."}) from exc
