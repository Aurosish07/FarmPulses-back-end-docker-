from django.db import models
from users.models import CustomUser
from farms.models import Farm

class Task(models.Model):
    TASK_STATUS_CHOICES = [
        ('to_be_started', 'To be started'),
        ('wip', 'WIP'),
        ('completed', 'Completed'),
    ]
    TASK_PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Med'),
        ('high', 'High'),
    ]

    task = models.CharField(max_length=255)
    status = models.CharField(max_length=20,choices=TASK_STATUS_CHOICES,default='to_be_started')
    priority = models.CharField(max_length=20,choices=TASK_PRIORITY_CHOICES,default='medium')
    due_date = models.DateField()
    assigned_to = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    farm = models.ForeignKey(Farm,on_delete=models.CASCADE)
    remark = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateField( blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.task
