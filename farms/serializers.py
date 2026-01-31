from rest_framework import serializers
from .models import Farm, FarmUser, FarmImage, FarmMaintenance
from django.core.validators import FileExtensionValidator
from users.serializers import CustomUserSerializer

class FarmSerializer(serializers.ModelSerializer):
    class Meta:
        model = Farm
        fields = '__all__'

class FarmUserSerializer(serializers.ModelSerializer):
    user = CustomUserSerializer(read_only=True)
    class Meta:
        model = FarmUser
        fields = '__all__'

class FarmImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = FarmImage
        fields = '__all__'

class FarmMaintenanceSerializer(serializers.ModelSerializer):
    maintenance_type_display = serializers.CharField(source='get_maintenance_type_display', read_only=True)

    class Meta:
        model = FarmMaintenance
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']