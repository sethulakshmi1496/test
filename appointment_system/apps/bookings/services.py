from django.db import transaction, IntegrityError
from django.utils import timezone
from rest_framework.exceptions import ValidationError, PermissionDenied

from apps.services.models import AppointmentSlot
from .models import Booking


class BookingService:
    @staticmethod
    def create_booking(user, slot_id: int) -> Booking:
        """
        Creates a booking for the given user and slot_id.

        Concurrency is handled via:
          - transaction.atomic(): wraps the entire check-then-create in a DB transaction
          - select_for_update(): locks the slot row until the transaction ends,
            preventing two concurrent requests from both passing the capacity check

        If MySQL's row-level lock causes a deadlock, Django raises OperationalError,
        which the view should let propagate (returns 500) — this is safer than silently
        overbooking. In practice, retries can be added at the view layer.
        """
        today = timezone.now().date()

        with transaction.atomic():
            # Lock the slot row for the duration of this transaction.
            try:
                slot = (
                    AppointmentSlot.objects
                    .select_for_update()
                    .select_related("service")
                    .get(pk=slot_id)
                )
            except AppointmentSlot.DoesNotExist:
                raise ValidationError({"slot_id": "Appointment slot not found."})

            # ── Business rule checks ────────────────────────────────────────
            if not slot.service.is_active:
                raise ValidationError({"slot_id": "This service is not accepting bookings."})

            if not slot.is_active:
                raise ValidationError({"slot_id": "This slot is not available for booking."})

            if slot.date < today:
                raise ValidationError({"slot_id": "Cannot book a past appointment slot."})

            # Count only CONFIRMED bookings to respect freed capacity from cancellations
            confirmed_count = slot.bookings.filter(status=Booking.CONFIRMED).count()
            if confirmed_count >= slot.capacity:
                raise ValidationError({"slot_id": "This slot is fully booked."})

            # Check if customer already has a booking for this slot
            if Booking.objects.filter(customer=user, slot=slot).exists():
                raise ValidationError({"slot_id": "You have already booked this slot."})

            # Queue number = current confirmed count + 1
            queue_number = confirmed_count + 1

            try:
                booking = Booking.objects.create(
                    customer=user,
                    service=slot.service,
                    slot=slot,
                    queue_number=queue_number,
                    status=Booking.CONFIRMED,
                )
            except IntegrityError:
                # Catches the unique_together constraint on (customer, slot)
                # as a safety net for any edge-case race conditions
                raise ValidationError({"slot_id": "You have already booked this slot."})

        return booking

    @staticmethod
    def cancel_booking(user, booking_id: int) -> Booking:
        """
        Cancels a booking after validating ownership and current status.
        """
        try:
            booking = (
                Booking.objects
                .select_related("customer", "service", "slot")
                .get(pk=booking_id)
            )
        except Booking.DoesNotExist:
            raise ValidationError({"detail": "Booking not found."})

        # Ownership check: admin can cancel anything, customer only their own
        if not user.is_admin and booking.customer != user:
            raise PermissionDenied("You do not have permission to cancel this booking.")

        if booking.status == Booking.COMPLETED:
            raise ValidationError({"detail": "Cannot cancel a completed appointment."})

        if booking.status == Booking.CANCELLED:
            raise ValidationError({"detail": "This booking is already cancelled."})

        booking.status = Booking.CANCELLED
        booking.cancelled_at = timezone.now()
        booking.save(update_fields=["status", "cancelled_at"])
        return booking
