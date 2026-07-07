from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin, IsAdminOrOwner
from .models import Booking
from .serializers import (
    BookingCreateSerializer,
    BookingDetailSerializer,
    BookingCreateResponseSerializer,
    QueueEntrySerializer,
)
from .services import BookingService


# ─── Customer Endpoints ────────────────────────────────────────────────────────

class CreateBookingView(APIView):
    """
    POST /api/bookings/
    Customer books an appointment slot.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        booking = BookingService.create_booking(
            user=request.user,
            slot_id=serializer.validated_data["slot_id"],
        )

        response_data = {
            "booking_reference": booking.booking_reference,
            "service": booking.service.name,
            "date": booking.slot.date,
            "time": booking.slot.start_time,
            "queue_number": booking.queue_number,
            "status": booking.status,
        }
        return Response(
            BookingCreateResponseSerializer(response_data).data,
            status=status.HTTP_201_CREATED,
        )


class MyBookingListView(generics.ListAPIView):
    """
    GET /api/bookings/my/
    Customer views their own booking history.
    """
    serializer_class = BookingDetailSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Booking.objects
            .filter(customer=self.request.user)
            .select_related("customer", "service", "slot")
            .order_by("-booked_at")
        )


class BookingDetailView(generics.RetrieveAPIView):
    """
    GET /api/bookings/{id}/
    Customer or admin views a single booking.
    """
    serializer_class = BookingDetailSerializer
    permission_classes = [IsAdminOrOwner]

    def get_queryset(self):
        return Booking.objects.select_related("customer", "service", "slot")

    def get_object(self):
        obj = generics.get_object_or_404(self.get_queryset(), pk=self.kwargs["pk"])
        self.check_object_permissions(self.request, obj)
        return obj


class CancelBookingView(APIView):
    """
    POST /api/bookings/{id}/cancel/
    Customer cancels their own booking; admin can cancel any booking.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        booking = BookingService.cancel_booking(user=request.user, booking_id=pk)
        return Response(
            BookingDetailSerializer(booking).data,
            status=status.HTTP_200_OK,
        )


# ─── Admin Endpoints ───────────────────────────────────────────────────────────

class AdminBookingListView(generics.ListAPIView):
    """
    GET /api/admin/bookings/
    Admin views all bookings with optional filtering by status and date.
    """
    serializer_class = BookingDetailSerializer
    permission_classes = [IsAdmin]

    def get_queryset(self):
        qs = (
            Booking.objects
            .select_related("customer", "service", "slot")
            .order_by("-booked_at")
        )
        status_filter = self.request.query_params.get("status")
        date_filter = self.request.query_params.get("date")

        if status_filter:
            qs = qs.filter(status=status_filter.upper())
        if date_filter:
            qs = qs.filter(slot__date=date_filter)
        return qs


class AdminQueueView(APIView):
    """
    GET /api/admin/queue/?date=YYYY-MM-DD
    Admin views the ordered queue for a given day.
    """
    permission_classes = [IsAdmin]

    def get(self, request):
        date_param = request.query_params.get("date")
        if not date_param:
            return Response(
                {"detail": "A 'date' query parameter is required (YYYY-MM-DD)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        bookings = (
            Booking.objects
            .filter(slot__date=date_param)
            .exclude(status=Booking.CANCELLED)
            .select_related("customer", "service", "slot")
            .order_by("service", "slot__start_time", "queue_number")
        )

        serializer = QueueEntrySerializer(bookings, many=True)
        return Response(serializer.data)


class AdminDashboardView(APIView):
    """
    GET /api/admin/dashboard/
    Aggregated statistics: today's counts, most booked service, busiest slot.
    All calculations are done at the DB level using ORM aggregations.
    """
    permission_classes = [IsAdmin]

    def get(self, request):
        today = timezone.now().date()

        # ── Today's summary ──────────────────────────────────────────────────
        today_counts = Booking.objects.filter(slot__date=today).aggregate(
            total_bookings=Count("id"),
            confirmed=Count("id", filter=Q(status=Booking.CONFIRMED)),
            completed=Count("id", filter=Q(status=Booking.COMPLETED)),
            cancelled=Count("id", filter=Q(status=Booking.CANCELLED)),
            no_show=Count("id", filter=Q(status=Booking.NO_SHOW)),
        )

        # ── Most booked service (all time) ───────────────────────────────────
        most_booked_service = (
            Booking.objects
            .values("service__name")
            .annotate(total_bookings=Count("id"))
            .order_by("-total_bookings")
            .first()
        )

        # ── Busiest slot time ────────────────────────────────────────────────
        busiest_slot = (
            Booking.objects
            .values("slot__start_time")
            .annotate(total_bookings=Count("id"))
            .order_by("-total_bookings")
            .first()
        )

        dashboard_data = {
            "today": today_counts,
            "most_booked_service": (
                {
                    "name": most_booked_service["service__name"],
                    "total_bookings": most_booked_service["total_bookings"],
                }
                if most_booked_service
                else None
            ),
            "busiest_slot": (
                {
                    "time": busiest_slot["slot__start_time"].strftime("%H:%M")
                    if busiest_slot
                    else None,
                    "total_bookings": busiest_slot["total_bookings"] if busiest_slot else 0,
                }
                if busiest_slot
                else None
            ),
        }

        return Response(dashboard_data)
