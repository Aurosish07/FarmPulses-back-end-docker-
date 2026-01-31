# serializers.py
from rest_framework import serializers
from rest_framework.fields import JSONField
from .models import Activity

class ActivitySerializer(serializers.ModelSerializer):
    nutrient = JSONField(required=False)
    crop_protection_agent = JSONField(required=False)
    activity = JSONField(required=False)
    class Meta:
        model = Activity
        fields = [
            "id",
            "farm",
            "activity_type",
            "date",
            "created_at",
            "updated_at",
            "plant_name",
            "no_of_plants",
            "variety",
            "vendor",
            "external_id",
            "plus_code",
            "planted_by",
            "optional_field",
            "remark",
            "picture",
            "field_produce",
            "quantity",
            "unit",
            "nutrient",
            "applied_on",
            "crop_protection_agent",
            "area",
            "activity",
            "plant_area",
            "type",
            "number",
            "plant_name_propagation",
            "plant_propagation_type",
        ]

    def create(self, validated_data):
        return Activity.objects.create(**validated_data)

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance
