from django.urls import path
from .views import dailylog_list, dailylog_detail

urlpatterns = [
    path('farms/<int:farm_id>/dailylogs/', dailylog_list, name='dailylog-list'),
    path('farms/<int:farm_id>/dailylogs/<int:pk>/', dailylog_detail, name='dailylog-detail'),
]