"""
Views for Service management and available-slot listing.
"""

from django.utils import timezone
from django.db.models import Count, Q, ExpressionWrapper, IntegerField, F
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsAdmin
from .filters import AvailableSlotFilter
from .models import AppointmentSlot, Service
from .serializers import (
    AvailableSlotSerializer,
    ServiceCreateUpdateSerializer,
    ServiceSerializer,
)


class ServiceListView(generics.ListAPIView):
    """
    GET /api/services/
    Public list of active services.
    """
    serializer_class = ServiceSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Service.objects.filter(is_active=True).order_by("name")


class AdminServiceCreateView(generics.CreateAPIView):
    """
    POST /api/admin/services/
    Admin creates a new service.
    """
    serializer_class = ServiceCreateUpdateSerializer
    permission_classes = [IsAdmin]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service = serializer.save()
        return Response(
            ServiceSerializer(service).data,
            status=status.HTTP_201_CREATED,
        )


class AdminServiceUpdateView(generics.UpdateAPIView):
    """
    PATCH /api/admin/services/{id}/
    Admin updates a service (partial update supported).
    """
    serializer_class = ServiceCreateUpdateSerializer
    permission_classes = [IsAdmin]
    queryset = Service.objects.all()
    http_method_names = ["patch"]

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", True)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        service = serializer.save()
        return Response(ServiceSerializer(service).data)


class AdminSlotCreateView(generics.CreateAPIView):
    """
    POST /api/admin/slots/
    Admin creates an appointment slot for a service.
    """
    permission_classes = [IsAdmin]

    def post(self, request, *args, **kwargs):
        from .serializers import AppointmentSlotSerializer
        serializer = AppointmentSlotSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Make sure the service is active
        service = serializer.validated_data["service"]
        if not service.is_active:
            return Response(
                {"detail": "Cannot create a slot for an inactive service."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        slot = serializer.save()
        return Response(
            AppointmentSlotSerializer(slot).data,
            status=status.HTTP_201_CREATED,
        )


class AvailableSlotListView(generics.ListAPIView):
    """
    GET /api/services/{service_id}/available-slots/
    Lists future, active slots for a service with booking counts.
    Supports filtering by ?date=YYYY-MM-DD and pagination.
    """
    serializer_class = AvailableSlotSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = AvailableSlotFilter

    def get_queryset(self):
        today = timezone.now().date()
        service_id = self.kwargs["service_id"]

        # Annotate each slot with the number of confirmed bookings
        # and the remaining capacity, all done at DB level.
        return (
            AppointmentSlot.objects.filter(
                service_id=service_id,
                service__is_active=True,
                is_active=True,
                date__gte=today,
            )
            .annotate(
                booked_count=Count(
                    "bookings",
                    filter=Q(bookings__status="CONFIRMED"),
                )
            )
            .annotate(
                remaining_slots=ExpressionWrapper(
                    F("capacity") - F("booked_count"),
                    output_field=IntegerField(),
                )
            )
            .select_related("service")
            .order_by("date", "start_time")
        )
