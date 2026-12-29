from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from .models import Appointment, AppointmentSlot, Branch, Doctor, Patient


class AppointmentApiTests(APITestCase):
    def setUp(self):
        self.patient_user = User.objects.create_user(email="patient@example.com", password="test-pass", role=User.Role.PATIENT)
        self.other_user = User.objects.create_user(email="other@example.com", password="test-pass", role=User.Role.PATIENT)
        self.patient = Patient.objects.create(user=self.patient_user, medical_record_number="MR-1", full_name="Patient One", phone="123")
        self.other_patient = Patient.objects.create(user=self.other_user, medical_record_number="MR-2", full_name="Patient Two", phone="456")
        self.doctor_user = User.objects.create_user(email="doctor@example.com", password="test-pass", role=User.Role.DOCTOR)
        self.doctor = Doctor.objects.create(user=self.doctor_user, license_number="LIC-1", specialization="General")
        self.branch = Branch.objects.create(name="Central", code="CEN", address="Main Street")
        start = timezone.now() + timedelta(days=2)
        self.slot = AppointmentSlot.objects.create(doctor=self.doctor, branch=self.branch, start_at=start, end_at=start + timedelta(minutes=30))
        self.client.force_authenticate(self.patient_user)

    def book(self, slot=None):
        return self.client.post("/api/appointments/", {"slot": slot or self.slot.pk, "reason": "Consultation"}, format="json")

    def test_successful_booking_and_available_slot_filter(self):
        response = self.book()
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Appointment.objects.get().patient, self.patient)
        available = self.client.get("/api/slots/", {"branch": self.branch.pk, "doctor": self.doctor.pk, "date": self.slot.start_at.date().isoformat()})
        self.assertEqual(available.status_code, 200)
        self.assertEqual(len(available.data), 0)

    def test_duplicate_booking_is_rejected(self):
        self.assertEqual(self.book().status_code, 201)
        self.assertEqual(self.book().status_code, 400)
        self.assertEqual(Appointment.objects.filter(status=Appointment.Status.BOOKED).count(), 1)

    def test_cancelled_slot_can_be_booked_again(self):
        first = self.book()
        cancel = self.client.post(f"/api/appointments/{first.data['id']}/cancel/")
        self.assertEqual(cancel.status_code, 200)
        second = self.book()
        self.assertEqual(second.status_code, 201, second.data)
        self.assertEqual(Appointment.objects.filter(slot=self.slot, status=Appointment.Status.BOOKED).count(), 1)

    def test_patient_cannot_view_or_cancel_another_patients_appointment(self):
        appointment = Appointment.objects.create(patient=self.other_patient, slot=self.slot)
        response = self.client.get("/api/appointments/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)
        cancel = self.client.post(f"/api/appointments/{appointment.pk}/cancel/")
        self.assertEqual(cancel.status_code, 404)
