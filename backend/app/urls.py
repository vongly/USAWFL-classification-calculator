from django.contrib import admin
from django.urls import path, include

from .health import health_check

urlpatterns = [
    path('healthz/', health_check, name='health-check'),
    path('api/admin/', admin.site.urls),
    path('api/', include('player_classifications.urls')),
]

urlpatterns += [
    path('api-auth/', include('rest_framework.urls')),
]
