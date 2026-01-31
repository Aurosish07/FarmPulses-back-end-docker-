from django.db import models
from farms.models import Farm
from users.models import CustomUser


class Activity(models.Model):
    ACTIVITY_TYPES = [
        ("Plantation", "Plantation"),
        ("Harvest", "Harvest"),
        ("Nutrient Management", "Nutrient Management"),
        ("Crop Protection", "Crop Protection"),
        ("Watering", "Watering"),
        ("Intercultural", "Intercultural"),
        ("Training and Pruning", "Training and Pruning"),
        ("Plant Propagation", "Plant Propagation"),
        ("Other", "Other"),
    ]

    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='activities')
    activity_type = models.CharField(max_length=50, choices=ACTIVITY_TYPES)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Plantation
    plant_name = models.CharField(max_length=255, blank=True, null=True)
    no_of_plants = models.IntegerField(blank=True, null=True)
    variety = models.CharField(max_length=255, blank=True, null=True)
    vendor = models.CharField(max_length=255, blank=True, null=True)
    external_id = models.CharField(max_length=255, blank=True, null=True)
    plus_code = models.CharField(max_length=255, blank=True, null=True)
    planted_by = models.CharField(max_length=255, blank=True, null=True)
    remark = models.TextField(blank=True, null=True)
    picture = models.CharField(max_length=255, blank=True, null=True)
    optional_field = models.CharField(max_length=255, blank=True, null=True)

    # Harvest
    field_produce = models.CharField(max_length=255, blank=True, null=True)
    quantity = models.FloatField(blank=True, null=True)
    unit = models.CharField(max_length=50, blank=True, null=True)

    # Nutrient Management
    nutrient = models.JSONField(blank=True, null=True)
    applied_on = models.CharField(max_length=255, blank=True, null=True)

    # Crop Protection
    crop_protection_agent = models.JSONField(blank=True, null=True)

    # Watering
    area = models.CharField(max_length=255, blank=True, null=True)

    # Intercultural Activity
    activity = models.JSONField(blank=True, null=True)

    # Training and Pruning
    plant_area = models.CharField(max_length=255, blank=True, null=True)

    # Plant Propagation
    type = models.CharField(max_length=255, blank=True, null=True)
    number = models.IntegerField(blank=True, null=True)
    plant_name_propagation = models.CharField(max_length=255, blank=True, null=True)
    plant_propagation_type = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"{self.activity_type} on {self.date} for farm {self.farm}"
