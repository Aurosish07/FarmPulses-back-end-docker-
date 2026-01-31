from django.urls import path
from .views import export_data

urlpatterns = [
    path('data/', export_data, name='export_data'),
]
