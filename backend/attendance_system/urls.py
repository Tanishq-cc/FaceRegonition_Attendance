from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from pymongo.errors import PyMongoError

from mongodb import ping_database


def health_check(request):
    try:
        ping_database()
    except PyMongoError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("", health_check, name="root_health_check"),
    path("health/", health_check, name="health_check"),
    path("api/students/", include("students.urls")),
    path("api/attendance/", include("attendance.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
