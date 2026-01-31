from django.db import models
from farms.models import Farm

class DailyLogAttachment(models.Model):
    file = models.URLField(blank=True, null=True)

    def __str__(self):
        return self.file.name
    
class DailyLog(models.Model):
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE)
    date = models.DateField()
    remark = models.TextField(blank=True, null=True)
    attachments = models.ManyToManyField(DailyLogAttachment, blank=True, related_name="daily_logs")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    optional_field = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"{self.farm.name} - {self.date}"
