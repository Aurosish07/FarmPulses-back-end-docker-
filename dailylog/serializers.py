from rest_framework import serializers
from .models import DailyLog, DailyLogAttachment

class DailyLogAttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyLogAttachment
        fields = ['id', 'file']

class DailyLogSerializer(serializers.ModelSerializer):
    attachments = DailyLogAttachmentSerializer(many=True, read_only=True)

    class Meta:
        model = DailyLog
        fields = ['id', 'farm', 'date', 'created_at', 'updated_at', 'remark', 'attachments', 'optional_field']

    def create(self, validated_data):
        daily_log = DailyLog.objects.create(**validated_data)
        return daily_log