from django.urls import path
from . import views

urlpatterns = [
    path('activities/', views.activity_list_create, name='activity-list-create'),
    path('activities/<int:pk>/', views.activity_detail, name='activity-detail'),
    path('activities/types/', views.activity_types, name='activity-types'),
    path('activities/upload-image/', views.activity_upload_image, name='activity-upload-image'),
]
