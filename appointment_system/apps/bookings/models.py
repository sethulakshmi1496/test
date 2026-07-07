import random
import string
from django.conf import settings
from django.db import models
from django.utils import timezone


def generate_booking_reference():
    """Generate a unique booking reference like BK-20260715-A8F2."""
    today = timezone.now().strftime("%Y%m%d")
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"BK-{today}-{suffix}"


class Booking(models.Model):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"
    NO_SHOW = "NO_SHOW"

    STATUS_CHOICES = [
        (CONFIRMED, "Confirmed"),
        (CANCELLED, "Cancelled"),
        (COMPLETED, "Completed"),
        (NO_SHOW, "No Show"),
    ]

    booking_reference = models.CharField(
        max_length=30,
        unique=True,
        default=generate_booking_reference,
        editable=False,
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    service = models.ForeignKey(
        "services.Service",
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    slot = models.ForeignKey(
        "services.AppointmentSlot",
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    queue_number = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=CONFIRMED)
    booked_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "bookings"
        ordering = ["slot__date", "slot__start_time", "queue_number"]
        # A customer can only have one active booking per slot
        unique_together = [["customer", "slot"]]

    def __str__(self):
        return f"{self.booking_reference} | {self.customer.get_full_name()} | Q{self.queue_number}"
