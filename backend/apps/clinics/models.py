
from django.conf import settings
from django.db import models
from django.db.models import F, Q


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Branch(TimestampedModel):
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=20, unique=True)
    address = models.TextField()
    phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.code})"


class Patient(TimestampedModel):
    class Gender(models.TextChoices):
        MALE = "MALE", "Male"
        FEMALE = "FEMALE", "Female"
        OTHER = "OTHER", "Other"
        UNSPECIFIED = "UNSPECIFIED", "Unspecified"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="patient_profile",
    )
    medical_record_number = models.CharField(max_length=30, unique=True)
    full_name = models.CharField(max_length=150)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(
        max_length=15,
        choices=Gender.choices,
        default=Gender.UNSPECIFIED,
    )
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)

    def __str__(self):
        return f"{self.full_name} ({self.medical_record_number})"


class Doctor(TimestampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="doctor_profile",
    )
    license_number = models.CharField(max_length=50, unique=True)
    specialization = models.CharField(max_length=150)
    consultation_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
    )
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Dr. {self.user.get_full_name() or self.user.email}"


class DoctorSchedule(TimestampedModel):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name="schedules",
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.CASCADE,
        related_name="doctor_schedules",
    )
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["weekday", "start_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "branch", "weekday", "start_time"],
                name="unique_doctor_schedule_start",
            ),
            models.CheckConstraint(
                condition=Q(end_time__gt=F("start_time")),
                name="doctor_schedule_end_after_start",
            ),
        ]

    def __str__(self):
        return (
            f"{self.doctor} - {self.branch} - "
            f"{self.get_weekday_display()}"
        )


class AppointmentSlot(TimestampedModel):
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT, related_name="appointment_slots")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="appointment_slots")
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["start_at"]
        constraints = [
            models.CheckConstraint(condition=Q(end_at__gt=F("start_at")), name="appointment_slot_end_after_start"),
            models.UniqueConstraint(fields=["doctor", "branch", "start_at"], name="unique_doctor_branch_slot_start"),
        ]

    def __str__(self):
        return f"{self.doctor} at {self.start_at}"


class Appointment(TimestampedModel):
    class Status(models.TextChoices):
        BOOKED = "BOOKED", "Booked"
        CANCELLED = "CANCELLED", "Cancelled"

    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name="appointments")
    slot = models.ForeignKey(AppointmentSlot, on_delete=models.PROTECT, related_name="appointments")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.BOOKED)
    reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["slot"], condition=Q(status="BOOKED"), name="unique_active_appointment_per_slot"),
        ]


class StaffBranchAssignment(TimestampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="branch_assignments")
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="staff_assignments")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "branch"], name="unique_staff_branch_assignment")]


class QueueCounter(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE)
    queue_date = models.DateField()
    next_serial = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["doctor", "branch", "queue_date"], name="unique_queue_counter_scope")]


class QueueEntry(TimestampedModel):
    class Status(models.TextChoices):
        WAITING = "WAITING", "Waiting"
        CALLED = "CALLED", "Called"
        IN_CONSULTATION = "IN_CONSULTATION", "In consultation"
        COMPLETED = "COMPLETED", "Completed"
        SKIPPED = "SKIPPED", "Skipped"

    appointment = models.OneToOneField(Appointment, on_delete=models.PROTECT, related_name="queue_entry")
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT, related_name="queue_entries")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="queue_entries")
    queue_date = models.DateField()
    serial_number = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.WAITING)

    class Meta:
        ordering = ["serial_number"]
        constraints = [models.UniqueConstraint(fields=["doctor", "branch", "queue_date", "serial_number"], name="unique_queue_serial_per_scope")]
