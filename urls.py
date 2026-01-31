from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('users.urls')),
    path('api/', include('farms.urls')),
    path('api/', include('inventory.urls')),
    path('api/', include('transactions.urls')),
    path('api/', include('dailylog.urls')),
    path('api/', include('activity.urls')),
    path('api/', include('attendances.urls')),
    path('api/', include('tasks.urls')),
    path('api/', include('dashboard.urls')),
    path('api/export/', include('export.urls')),
]
