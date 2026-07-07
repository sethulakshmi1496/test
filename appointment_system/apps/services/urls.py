"""
URL patterns for services and slots.
"""

from django.urls import path

from .views import (
    AdminServiceCreateView,
    AdminServiceUpdateView,
    AdminSlotCreateView,
    AvailableSlotListView,
    ServiceListView,
)

urlpatterns = [
    # Public / Customer
    path("services/", ServiceListView.as_view(), name="service-list"),
    path(
        "services/<int:service_id>/available-slots/",
        AvailableSlotListView.as_view(),
        name="service-available-slots",
    ),
    # Admin
    path("admin/services/", AdminServiceCreateView.as_view(), name="admin-service-create"),
    path("admin/services/<int:pk>/", AdminServiceUpdateView.as_view(), name="admin-service-update"),
    path("admin/slots/", AdminSlotCreateView.as_view(), name="admin-slot-create"),
]
