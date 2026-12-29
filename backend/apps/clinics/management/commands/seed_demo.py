from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.clinics.models import AppointmentSlot, Branch, Doctor, DoctorSchedule, Patient, StaffBranchAssignment

User = get_user_model()
PASSWORD = "ClinicDemo2026!"


class Command(BaseCommand):
    help = "Create idempotent fictional ClinicFlow demo accounts, branches, schedules and available slots."

    def handle(self, *args, **options):
        admin, created = User.objects.get_or_create(
            email="admin@clinicflow.demo",
            defaults={"first_name": "Demo Administrator", "role": User.Role.ADMIN, "is_staff": True},
        )
        if created:
            admin.set_password(PASSWORD)
            admin.save(update_fields=["password"])
        branches_data = [
            ("ClinicFlow Dhanmondi", "DEMO-DHA", "House 12, Road 5, Dhanmondi, Dhaka"),
            ("ClinicFlow Gulshan", "DEMO-GUL", "Plot 8, Road 45, Gulshan, Dhaka"),
            ("ClinicFlow Uttara", "DEMO-UTT", "Sector 7, Road 12, Uttara, Dhaka"),
        ]
        branches = [Branch.objects.get_or_create(code=code, defaults={"name": name, "address": address})[0] for name, code, address in branches_data]
        doctors_data = [
            ("dr.rahman@clinicflow.demo", "Amina", "Rahman", "Cardiology", "DEMO-LIC-101", 0),
            ("dr.hossain@clinicflow.demo", "Farid", "Hossain", "Dermatology", "DEMO-LIC-102", 1),
            ("dr.sultana@clinicflow.demo", "Nadia", "Sultana", "General Medicine", "DEMO-LIC-103", 2),
        ]
        doctors = []
        for email, first, last, specialty, license_no, branch_index in doctors_data:
            user, created = User.objects.get_or_create(email=email, defaults={"first_name": first, "last_name": last, "role": User.Role.DOCTOR})
            if created:
                user.set_password(PASSWORD); user.save(update_fields=["password"])
            doctor, _ = Doctor.objects.get_or_create(user=user, defaults={"license_number": license_no, "specialization": specialty, "consultation_fee": Decimal("1000.00")})
            doctors.append((doctor, branches[branch_index]))
        reception_data = [("reception.dhanmondi@clinicflow.demo", "Sara", branches[0]), ("reception.gulshan@clinicflow.demo", "Imran", branches[1])]
        for email, name, branch in reception_data:
            user, created = User.objects.get_or_create(email=email, defaults={"first_name": name, "role": User.Role.RECEPTIONIST})
            if created:
                user.set_password(PASSWORD); user.save(update_fields=["password"])
            StaffBranchAssignment.objects.get_or_create(user=user, branch=branch)
        patient_data = [
            ("patient01@clinicflow.demo", "Demo Patient One", "DEMO-MR-001", "01700000001"),
            ("patient02@clinicflow.demo", "Demo Patient Two", "DEMO-MR-002", "01700000002"),
            ("patient03@clinicflow.demo", "Demo Patient Three", "DEMO-MR-003", "01700000003"),
            ("patient04@clinicflow.demo", "Demo Patient Four", "DEMO-MR-004", "01700000004"),
            ("patient05@clinicflow.demo", "Demo Patient Five", "DEMO-MR-005", "01700000005"),
        ]
        for email, name, mrn, phone in patient_data:
            user, created = User.objects.get_or_create(email=email, defaults={"first_name": name, "role": User.Role.PATIENT})
            if created:
                user.set_password(PASSWORD); user.save(update_fields=["password"])
            Patient.objects.get_or_create(user=user, defaults={"medical_record_number": mrn, "full_name": name, "phone": phone, "email": email})

        now = timezone.localtime()
        first_day = now.date()
        for doctor, branch in doctors:
            for offset in range(5):
                day = first_day + timedelta(days=offset)
                # Weekday schedule is reused across the demo horizon; concrete slots are generated separately.
                DoctorSchedule.objects.get_or_create(doctor=doctor, branch=branch, weekday=day.weekday(), start_time=time(9, 0), defaults={"end_time": time(13, 0)})
                for hour in (9, 10, 11, 12):
                    local_start = timezone.make_aware(datetime.combine(day, time(hour, 0)), timezone.get_current_timezone())
                    if local_start <= timezone.now() + timedelta(minutes=15):
                        continue
                    for minute in (0, 30):
                        start = local_start + timedelta(minutes=minute)
                        end = start + timedelta(minutes=30)
                        AppointmentSlot.objects.get_or_create(doctor=doctor, branch=branch, start_at=start, defaults={"end_at": end, "is_available": True})
        self.stdout.write(self.style.SUCCESS("ClinicFlow demo data is ready (existing accounts and appointments were preserved)."))
        self.stdout.write(f"Temporary password for all demo accounts: {PASSWORD}")
