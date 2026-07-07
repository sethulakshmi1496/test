"""
Django admin configuration for bookings app.
"""

from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = [
        "booking_reference", "customer", "service",
        "slot", "queue_number", "status", "booked_at",
    ]
    list_filter = ["status", "slot__date", "service"]
    search_fields = ["booking_reference", "customer__email", "customer__first_name"]
    raw_id_fields = ["customer", "service", "slot"]
    readonly_fields = ["booking_reference", "queue_number", "booked_at"]
    ordering = ["-booked_at"]
