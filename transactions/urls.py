# urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('farms/<int:farm_id>/transactions/', views.transaction_list, name='transaction-list'),
    path('farms/<int:farm_id>/transactions/<int:pk>/', views.transaction_detail, name='transaction-detail'),
    path('farms/<int:farm_id>/transactions/stats/', views.transaction_stats, name='transaction-stats'),
]