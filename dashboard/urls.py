from django.urls import path
from .views import *

urlpatterns = [
    path('api/dashboard/<int:farm_id>/', dashboard_data, name='dashboard_data'),
    path('api/dashboard/<int:farm_id>/stats/', dashboard_stats, name='dashboard_stats'),
    path('api/dashboard/<int:farm_id>/charts/', dashboard_charts, name='dashboard_charts'),
]
