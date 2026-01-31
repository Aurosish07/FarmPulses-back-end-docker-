from rest_framework import serializers
from .models import Attendance

class AttendanceSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='farm_user.user.get_full_name', read_only=True)
    user_email = serializers.CharField(source='farm_user.user.email', read_only=True)
    farm_name = serializers.CharField(source='farm_user.farm.name', read_only=True)
    
    class Meta:
        model = Attendance
        fields = [
            'id', 'date', 'attendance_type', 
            'user_name', 'user_email', 'farm_name',
            'farm_user'
        ]
        read_only_fields = ['id']
