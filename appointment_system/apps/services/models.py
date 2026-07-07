"""
Models for Service and AppointmentSlot.
"""

from django.db import models


class Service(models.Model):
    """
    Represents a bookable service (e.g., Passport Verification, Vehicle Service).
    """
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    duration_minutes = models.PositiveIntegerField(help_text="Duration of each appointment in minutes.")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "services"
        ordering = ["name"]

    def __str__(self):
        return self.name


class AppointmentSlot(models.Model):
    """
    A specific time slot for a service, with a defined capacity.
    """
    service = models.ForeignKey(
        Service, on_delete=models.CASCADE, related_name="slots"
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    capacity = models.PositiveIntegerField(help_text="Maximum number of customers for this slot.")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "appointment_slots"
        ordering = ["date", "start_time"]
        # Prevent duplicate slots for the same service on the same date/time
        unique_together = [["service", "date", "start_time"]]

    def __str__(self):
        return f"{self.service.name} | {self.date} {self.start_time}"
