from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.clinics.api import AppointmentSlotViewSet, AppointmentViewSet, QueueViewSet

router = DefaultRouter()
router.register("slots", AppointmentSlotViewSet, basename="appointment-slot")
router.register("appointments", AppointmentViewSet, basename="appointment")
router.register("queues", QueueViewSet, basename="queue")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", include("apps.health.urls")),
    path("api/", include(router.urls)),
]
