from django.urls import path
from . import views

urlpatterns = [
    path('farms/', views.list_farms, name='list_farms'),
    path('farms/<int:farm_id>/', views.view_farm_by_id, name='view_farm_by_id'),
    path('farms/create/', views.create_farm, name='create_farm'),
    path('farms/<int:farm_id>/update/', views.update_farm, name='update_farm'),
    path('farms/<int:farm_id>/delete/', views.delete_farm, name='delete_farm'),
    path('farm/assign-user/', views.assign_user_to_farm, name='assign_user_to_farm'),
    path('farm/unassign-user/', views.unassign_user_from_farm, name='unassign_user_from_farm'),
    path('farms/<int:farm_id>/images/', views.farm_image_list, name='farm_image_list'),
    path('farms/<int:farm_id>/images/<int:pk>/', views.farm_image_detail, name='farm_image_detail'),
    path('farms/<int:farm_id>/count/', views.farm_plant_user_count, name='farm_plant_user_count'),
    path('farms/<int:farm_id>/users/', views.list_farm_users, name='list_farm_users'),
    # Maintenance endpoints
    path('farms/<int:farm_id>/maintenance/', views.farm_maintenance_list, name='farm-maintenance-list'),
    path('farms/<int:farm_id>/maintenance/<int:pk>/', views.farm_maintenance_detail, name='farm-maintenance-detail'),
    path('farms/<int:farm_id>/maintenance/<int:pk>/complete/', views.mark_maintenance_complete, name='mark-maintenance-complete'),
    path('farms/<int:farm_id>/maintenance/summary/', views.farm_maintenance_summary, name='farm-maintenance-summary'),
]
