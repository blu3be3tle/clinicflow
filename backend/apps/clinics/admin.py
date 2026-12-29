from django.contrib import admin
from .models import Branch, Patient, Doctor, DoctorSchedule

admin.site.register(Branch)
admin.site.register(Patient)
admin.site.register(Doctor)
admin.site.register(DoctorSchedule)