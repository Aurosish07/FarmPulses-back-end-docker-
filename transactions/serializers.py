# serializers.py
from rest_framework import serializers
from .models import Transaction

class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')

    def validate(self, data):
        """Custom validation for transaction items based on type"""
        transaction_type = data.get('type')
        
        if transaction_type == 'income' and not data.get('income_item'):
            raise serializers.ValidationError({'income_item': 'Income item is required for income transactions.'})
        if transaction_type == 'expense' and not data.get('expense_item'):
            raise serializers.ValidationError({'expense_item': 'Expense item is required for expense transactions.'})
            
        return data
