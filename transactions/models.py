from django.db import models
from farms.models import Farm

class Transaction(models.Model):
    TRANSACTION_TYPES = (
        ('income', 'Income'),
        ('expense', 'Expense'),
    )
    
    date = models.DateField()
    buyer = models.CharField(max_length=255, blank=True, null=True)
    vendor = models.CharField(max_length=255, blank=True, null=True)
    category = models.CharField(max_length=255)
    income_item = models.CharField(max_length=255, blank=True, null=True)
    expense_item = models.CharField(max_length=255, blank=True, null=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    unit = models.CharField(max_length=50, blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    optional_field = models.CharField(max_length=255, blank=True, null=True)
    remark = models.TextField(blank=True, null=True)
    attachment = models.URLField(max_length=500, blank=True, null=True)
    type = models.CharField(max_length=10, choices=TRANSACTION_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.category} - {self.amount}"
