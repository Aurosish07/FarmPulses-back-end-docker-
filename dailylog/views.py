from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from .models import DailyLog, DailyLogAttachment
from .serializers import DailyLogSerializer
from farms.models import Farm
from django.db.models import Q
import os
import boto3

@api_view(['GET', 'POST'])
def dailylog_list(request, farm_id):
    try:
        farm = Farm.objects.get(pk=farm_id)
    except Farm.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        # Get date filters
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        ordering = request.query_params.get('ordering', '-date')

        # Query daily logs with farm_id and date filters
        queryset = DailyLog.objects.filter(farm_id=farm_id)

        if start_date:
            queryset = queryset.filter(Q(date__gte=start_date))
        if end_date:
            queryset = queryset.filter(Q(date__lte=end_date))

        # Apply ordering
        valid_ordering_fields = [
            'date', '-date', 'created_at', '-created_at'
        ]
        if ordering in valid_ordering_fields:
            queryset = queryset.order_by(ordering)
        else:
            queryset = queryset.order_by('-date')
        
        # Pagination
        paginator = PageNumberPagination()
        paginator.page_size = 10  # Default page size, can be adjusted
        
        page = paginator.paginate_queryset(queryset, request)
        serializer = DailyLogSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    elif request.method == 'POST':
        data = request.data.dict()
        data['farm'] = farm.id

        # Check if a daily log already exists for this farm and date
        existing_log = DailyLog.objects.filter(farm=farm, date=data.get('date')).first()
        if existing_log:
            return Response(
                {'error': 'A daily log for this date already exists. Only one daily log is allowed per day.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = DailyLogSerializer(data=data)
        if serializer.is_valid():
            daily_log = serializer.save()

            # Handle attachments
            attachments = request.FILES.getlist('attachment_files')
            AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
            AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
            AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
            s3 = boto3.client('s3', aws_access_key_id=AWS_ACCESS_KEY_ID, aws_secret_access_key=AWS_SECRET_ACCESS_KEY)

            if attachments:
                for attachment in attachments:
                    # Generate filename: farm_name_ddmmyy_increment.ext
                    farm_name = farm.name.replace(' ', '_').lower()
                    date_str = daily_log.date.strftime('%d%m%y')
                    existing_count = DailyLogAttachment.objects.filter(daily_logs=daily_log).count()
                    ext = os.path.splitext(attachment.name)[1]
                    filename = f"daily_log_attachments/{daily_log.id}/{farm_name}_{date_str}_{existing_count+1}{ext}"
                    try:
                        s3.upload_fileobj(attachment, AWS_STORAGE_BUCKET_NAME, filename, ExtraArgs={'ContentType': attachment.content_type})
                        attachment_url = f"https://{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/{filename}"
                        daily_log_attachment = DailyLogAttachment.objects.create(file=attachment_url)
                        daily_log.attachments.add(daily_log_attachment)
                    except Exception as e:
                        print(f"Error uploading to S3: {e}")

            return Response(DailyLogSerializer(daily_log).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET', 'PUT', 'DELETE'])
def dailylog_detail(request, farm_id, pk):
    try:
        farm = Farm.objects.get(pk=farm_id)
        dailylog = DailyLog.objects.get(pk=pk, farm=farm)
    except Farm.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)
    except DailyLog.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = DailyLogSerializer(dailylog)
        return Response(serializer.data)

    elif request.method == 'PUT':
        data = request.data.dict()
        data['farm'] = farm.id
        serializer = DailyLogSerializer(dailylog, data=data)
        if serializer.is_valid():
            serializer.save()

            # Handle attachments
            attachments = request.FILES.getlist('attachment_files')
            AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
            AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
            AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
            s3 = boto3.client('s3', aws_access_key_id=AWS_ACCESS_KEY_ID, aws_secret_access_key=AWS_SECRET_ACCESS_KEY)

            # Add new attachments
            if attachments:
                for attachment in attachments:
                    filename = f"daily_log_attachments/{dailylog.id}/{attachment.name}"
                    try:
                        s3.upload_fileobj(attachment, AWS_STORAGE_BUCKET_NAME, filename, ExtraArgs={'ContentType': attachment.content_type})
                        attachment_url = f"https://{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/{filename}"
                        daily_log_attachment = DailyLogAttachment.objects.create(file=attachment_url)
                        dailylog.attachments.add(daily_log_attachment)
                    except Exception as e:
                        print(f"Error uploading to S3: {e}")

            return Response(DailyLogSerializer(dailylog).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        dailylog.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
