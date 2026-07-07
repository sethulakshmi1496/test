from rest_framework import serializers
from .models import Booking


class BookingCreateSerializer(serializers.Serializer):
    """
    Accepts only slot_id; all validation and creation happens in the view
    via a database transaction to ensure concurrency safety.
    """
    slot_id = serializers.IntegerField()


class BookingDetailSerializer(serializers.ModelSerializer):
    """
    Full booking detail for customer/admin views.
    Uses select_related to avoid N+1 queries.
    """
    service_name = serializers.CharField(source="service.name", read_only=True)
    slot_date = serializers.DateField(source="slot.date", read_only=True)
    slot_start_time = serializers.TimeField(source="slot.start_time", read_only=True, format="%H:%M")
    customer_name = serializers.CharField(source="customer.get_full_name", read_only=True)
    customer_email = serializers.CharField(source="customer.email", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "booking_reference",
            "customer_name",
            "customer_email",
            "service_name",
            "slot_date",
            "slot_start_time",
            "queue_number",
            "status",
            "booked_at",
            "cancelled_at",
        ]


class BookingCreateResponseSerializer(serializers.Serializer):
    """
    Response shape returned after a successful booking.
    """
    booking_reference = serializers.CharField()
    service = serializers.CharField()
    date = serializers.DateField()
    time = serializers.TimeField(format="%H:%M")
    queue_number = serializers.IntegerField()
    status = serializers.CharField()


class QueueEntrySerializer(serializers.ModelSerializer):
    """
    Used in the daily queue admin view.
    Matches the spec response format exactly:
      queue_number, booking_reference, customer, service, status
    """
    customer = serializers.SerializerMethodField()
    service = serializers.CharField(source="service.name", read_only=True)

    class Meta:
        model = Booking
        fields = ["queue_number", "booking_reference", "customer", "service", "status"]

    def get_customer(self, obj):
        return obj.customer.get_full_name()
