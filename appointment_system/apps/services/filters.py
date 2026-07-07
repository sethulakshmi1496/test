"""
Filter classes for AppointmentSlot.
"""

import django_filters
from .models import AppointmentSlot


class AvailableSlotFilter(django_filters.FilterSet):
    date = django_filters.DateFilter(field_name="date")
    date_from = django_filters.DateFilter(field_name="date", lookup_expr="gte")
    date_to = django_filters.DateFilter(field_name="date", lookup_expr="lte")

    class Meta:
        model = AppointmentSlot
        fields = ["date", "date_from", "date_to"]
