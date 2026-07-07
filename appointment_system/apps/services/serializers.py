"""
Serializers for Service and AppointmentSlot.
"""

from rest_framework import serializers

from .models import AppointmentSlot, Service


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = [
            "id", "name", "description", "duration_minutes",
            "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class ServiceCreateUpdateSerializer(serializers.ModelSerializer):
    """Used by admin to create/update services."""

    class Meta:
        model = Service
        fields = ["name", "description", "duration_minutes", "is_active"]

    def validate_duration_minutes(self, value):
        if value <= 0:
            raise serializers.ValidationError("Duration must be greater than 0.")
        return value


class AppointmentSlotSerializer(serializers.ModelSerializer):
    service_name = serializers.CharField(source="service.name", read_only=True)

    class Meta:
        model = AppointmentSlot
        fields = [
            "id", "service", "service_name", "date",
            "start_time", "end_time", "capacity", "is_active", "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        if attrs.get("start_time") and attrs.get("end_time"):
            if attrs["start_time"] >= attrs["end_time"]:
                raise serializers.ValidationError(
                    {"end_time": "End time must be after start time."}
                )
        return attrs


class AvailableSlotSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for the public available-slots endpoint.
    booked_count and remaining_slots are annotated by the queryset.
    """
    slot_id = serializers.IntegerField(source="id")
    start_time = serializers.TimeField(format="%H:%M")
    booked_count = serializers.IntegerField()
    remaining_slots = serializers.IntegerField()

    class Meta:
        model = AppointmentSlot
        fields = ["slot_id", "date", "start_time", "capacity", "booked_count", "remaining_slots"]
