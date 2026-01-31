from django.db import models
from django.conf import settings

class Farm(models.Model):
    # Step 1: Basic Details
    name = models.CharField(max_length=255)
    short_name = models.CharField(max_length=100, null=True, blank=True)

    address_line1 = models.CharField(max_length=255, null=True, blank=True)
    address_line2 = models.CharField(max_length=255, null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)
    pincode = models.CharField(max_length=10, null=True, blank=True)
    state = models.CharField(max_length=100, null=True, blank=True)
    country = models.CharField(max_length=100, default="India")

    mobile = models.CharField(max_length=15, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)

    plus_code = models.CharField(max_length=20, null=True, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    area_unit = models.CharField(max_length=10, default="Acre", null=True, blank=True)
    ownership_type = models.CharField(max_length=20, default="Own", null=True, blank=True)

    optional_field1 = models.CharField(max_length=255, null=True, blank=True)
    optional_field2 = models.CharField(max_length=255, null=True, blank=True)

    # Soft delete
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.state}, {self.country}"

    def soft_delete(self):
        """Soft delete the farm and remove all associated users"""
        from django.utils import timezone
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()

        # Remove all associated farm users
        FarmUser.objects.filter(farm=self).delete()


class FarmUser(models.Model):
    ROLE_CHOICES = [
        ('owner', 'Owner'),
        ('manager', 'Manager'),
        ('worker', 'Worker'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='worker')
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'farm')

    def __str__(self):
        return f"{self.user.username} - {self.farm.name} ({self.role})"

class FarmImage(models.Model):
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE)
    image = models.CharField(max_length=255)

    def __str__(self):
        return self.image

class FarmMaintenance(models.Model):
    MAINTENANCE_TYPE_CHOICES = [
        ('electricity', 'Electricity'),
        ('cctv', 'CCTV'),
        ('borewell', 'Borewell'),
        ('water_tank', 'Water Tank'),
    ]

    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='maintenance_records')
    maintenance_type = models.CharField(max_length=20, choices=MAINTENANCE_TYPE_CHOICES)
    maintenance_date = models.DateField(help_text="Date when maintenance was completed")
    next_maintenance_date = models.DateField(null=True, blank=True, help_text="Date when next maintenance is scheduled")
    description = models.TextField(null=True, blank=True, help_text="Details about the maintenance work")
    cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    vendor = models.CharField(max_length=255, null=True, blank=True)
    vendor_contact = models.CharField(max_length=15, null=True, blank=True)
    is_completed = models.BooleanField(default=True, help_text="False if this is a scheduled future maintenance")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-maintenance_date', '-created_at']

    def __str__(self):
        return f"{self.farm.name} - {self.get_maintenance_type_display()} - {self.maintenance_date}"
