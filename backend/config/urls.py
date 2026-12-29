from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.clinics.api import AppointmentSlotViewSet, AppointmentViewSet

router = DefaultRouter()
router.register("slots", AppointmentSlotViewSet, basename="appointment-slot")
router.register("appointments", AppointmentViewSet, basename="appointment")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", include("apps.health.urls")),
    path("api/", include(router.urls)),
]
