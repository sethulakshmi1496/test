"""
Django admin configuration for services app.
"""

from django.contrib import admin

from .models import AppointmentSlot, Service


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ["name", "duration_minutes", "is_active", "created_at"]
    list_filter = ["is_active"]
    search_fields = ["name"]


@admin.register(AppointmentSlot)
class AppointmentSlotAdmin(admin.ModelAdmin):
    list_display = ["service", "date", "start_time", "end_time", "capacity", "is_active"]
    list_filter = ["is_active", "date", "service"]
    search_fields = ["service__name"]
    raw_id_fields = ["service"]
