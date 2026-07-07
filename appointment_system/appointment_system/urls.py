
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    # API routes
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.services.urls")),
    path("api/", include("apps.bookings.urls")),
]
