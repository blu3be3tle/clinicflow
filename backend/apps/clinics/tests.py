from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from .models import Appointment, AppointmentSlot, Branch, Doctor, Patient, QueueEntry, StaffBranchAssignment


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

    def queue_fixture(self, count=1):
        receptionist = User.objects.create_user(email="reception@example.com", password="test-pass", role=User.Role.RECEPTIONIST)
        StaffBranchAssignment.objects.create(user=receptionist, branch=self.branch)
        self.client.force_authenticate(receptionist)
        appointments = []
        for i in range(count):
            slot = AppointmentSlot.objects.create(doctor=self.doctor, branch=self.branch, start_at=self.slot.start_at + timedelta(minutes=30 * (i + 1)), end_at=self.slot.end_at + timedelta(minutes=30 * (i + 1)))
            appointments.append(Appointment.objects.create(patient=self.patient, slot=slot))
        return appointments

    def test_check_in_assigns_serial_and_rejects_duplicate(self):
        appointment = self.queue_fixture()[0]
        url = f"/api/appointments/{appointment.pk}/check_in/"
        response = self.client.post(url)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["serial_number"], 1)
        self.assertEqual(self.client.post(url).status_code, 409)

    def test_serials_are_sequential_and_call_next_selects_first(self):
        appointments = self.queue_fixture(2)
        entries = [self.client.post(f"/api/appointments/{a.pk}/check_in/").data for a in appointments]
        self.assertEqual([e["serial_number"] for e in entries], [1, 2])
        response = self.client.post("/api/queues/call_next/", {"doctor": self.doctor.pk, "branch": self.branch.pk, "date": appointments[0].slot.start_at.date().isoformat()}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["id"], entries[0]["id"])
        self.assertEqual(response.data["status"], QueueEntry.Status.CALLED)

    def test_patient_booking_ignores_submitted_patient_identifier(self):
        response = self.client.post("/api/appointments/", {"slot": self.slot.pk, "patient": self.other_patient.pk}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Appointment.objects.get().patient, self.patient)

    def test_receptionist_can_book_only_at_assigned_branch(self):
        receptionist = User.objects.create_user(email="assigned-rec@example.com", password="pass", role=User.Role.RECEPTIONIST)
        StaffBranchAssignment.objects.create(user=receptionist, branch=self.branch)
        self.client.force_authenticate(receptionist)
        good = self.client.post("/api/appointments/", {"slot": self.slot.pk, "patient": self.patient.pk, "branch": self.branch.pk}, format="json")
        self.assertEqual(good.status_code, 201, good.data)
        other_branch = Branch.objects.create(name="Other", code="OTH", address="Elsewhere")
        other_slot = AppointmentSlot.objects.create(doctor=self.doctor, branch=other_branch, start_at=self.slot.start_at + timedelta(days=1), end_at=self.slot.end_at + timedelta(days=1))
        denied = self.client.post("/api/appointments/", {"slot": other_slot.pk, "patient": self.patient.pk, "branch": other_branch.pk}, format="json")
        self.assertEqual(denied.status_code, 403)

    def test_admin_can_book_for_another_patient_and_doctor_cannot_book(self):
        admin = User.objects.create_user(email="admin-booking@example.com", password="pass", role=User.Role.ADMIN)
        self.client.force_authenticate(admin)
        response = self.client.post("/api/appointments/", {"slot": self.slot.pk, "patient": self.other_patient.pk, "branch": self.branch.pk}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Appointment.objects.get().patient, self.other_patient)
        self.client.force_authenticate(self.doctor_user)
        denied = self.client.post("/api/appointments/", {"slot": self.slot.pk}, format="json")
        self.assertEqual(denied.status_code, 403)
