"""
URL patterns for booking endpoints (customer and admin).
"""

from django.urls import path

from .views import (
    AdminBookingListView,
    AdminDashboardView,
    AdminQueueView,
    BookingDetailView,
    CancelBookingView,
    CreateBookingView,
    MyBookingListView,
)

urlpatterns = [
    # Customer
    path("bookings/", CreateBookingView.as_view(), name="booking-create"),
    path("bookings/my/", MyBookingListView.as_view(), name="booking-my-list"),
    path("bookings/<int:pk>/", BookingDetailView.as_view(), name="booking-detail"),
    path("bookings/<int:pk>/cancel/", CancelBookingView.as_view(), name="booking-cancel"),
    # Admin
    path("admin/bookings/", AdminBookingListView.as_view(), name="admin-booking-list"),
    path("admin/queue/", AdminQueueView.as_view(), name="admin-queue"),
    path("admin/dashboard/", AdminDashboardView.as_view(), name="admin-dashboard"),
]
