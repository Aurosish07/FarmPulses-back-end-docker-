from django.urls import path
from .views import attendance_list_create, attendance_detail, user_attendance_summary, user_monthly_attendance

urlpatterns = [
    path('attendances/', attendance_list_create),
    path('attendances/<int:pk>/', attendance_detail),
    path('attendance/monthly/', user_monthly_attendance, name='user_monthly_attendance'),
    path('attendance/summary/', user_attendance_summary, name='user_attendance_summary'),

]