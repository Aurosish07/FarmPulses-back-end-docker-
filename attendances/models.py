from django.db import models
from farms.models import FarmUser

class Attendance(models.Model):
    ATTENDANCE_TYPES = [
        ('full_day', 'Full Day'),
        ('half_day', 'Half Day'),
        ('absent', 'Absent'),
        ('quarter', 'Quarter'),
    ]
    farm_user = models.ForeignKey(FarmUser, on_delete=models.CASCADE)
    date = models.DateField()
    attendance_type = models.CharField(max_length=20, choices=ATTENDANCE_TYPES, default='full_day')

    class Meta:
        unique_together = ('farm_user', 'date')

    def __str__(self):
        return f"{self.farm_user.user.email} - {self.farm_user.farm.name} - {self.date} - {self.attendance_type}"
