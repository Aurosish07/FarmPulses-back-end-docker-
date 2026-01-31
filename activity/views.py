import os
from datetime import datetime
from django.core.files.storage import default_storage
from django.utils.translation import gettext_lazy as _
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import boto3
from django.db.models import Q
from rest_framework.pagination import PageNumberPagination


from .models import Activity
from .serializers import ActivitySerializer

ACTIVITY_TYPES = [
    "Plantation",
    "Harvest",
    "Nutrient Management",
    "Crop Protection",
    "Watering",
    "Interculturale",
    "Training and Pruning",
    "Plant Propagation",
]

@api_view(['GET', 'POST'])
def activity_list_create(request):
    if request.method == 'GET':
        farm_id = request.query_params.get('farm_id')
        if not farm_id:
            return Response({'detail': 'farm_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Get date and activity type filters
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        activity_type = request.query_params.get('activity_type')
        search = request.query_params.get('search')
        ordering = request.query_params.get('ordering', '-date')

        # Query activities with farm_id and filters
        queryset = Activity.objects.filter(farm_id=farm_id)

        if start_date:
            queryset = queryset.filter(Q(date__gte=start_date))
        if end_date:
            queryset = queryset.filter(Q(date__lte=end_date))
        if activity_type:
            queryset = queryset.filter(activity_type=activity_type)

        # Add search functionality for external_id, plant_name, variety
        if search:
            queryset = queryset.filter(
                Q(external_id__icontains=search) |
                Q(plant_name__icontains=search) |
                Q(variety__icontains=search)
            )

        # Apply ordering
        valid_ordering_fields = [
            'date', '-date', 'created_at', '-created_at',
            'activity_type', '-activity_type', 'id', '-id'
        ]
        if ordering in valid_ordering_fields:
            queryset = queryset.order_by(ordering)
        else:
            # Default ordering (latest first)
            queryset = queryset.order_by('-date', '-id')
        
        # Pagination
        paginator = PageNumberPagination()
        paginator.page_size = 10  # Default page size, can be adjusted
        
        page = paginator.paginate_queryset(queryset, request)
        serializer = ActivitySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    elif request.method == 'POST':
        data = request.data.copy()
        print(data)
        # Handle image upload
        if request.FILES.get('picture'):
            image = request.FILES.get('picture')
            AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
            AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
            AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
            
            s3 = boto3.client('s3', aws_access_key_id=AWS_ACCESS_KEY_ID, aws_secret_access_key=AWS_SECRET_ACCESS_KEY)

            name_part = (
                data.get('plant_name') or
                data.get('field_produce') or
                "activity"
            ).replace(" ", "_")

            date_str = data.get('date') or datetime.now().strftime('%Y%m%d')
            filename = f"{date_str}-{name_part}.jpg"
            
            s3_key = f"activity_images/{filename}"
            try:
                s3.upload_fileobj(image, AWS_STORAGE_BUCKET_NAME, s3_key, ExtraArgs={'ContentType': image.content_type})
                image_url = f"https://{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/{s3_key}"
                data['picture'] = image_url
            except Exception as e:
                print(f"Error uploading to S3: {e}")
                data['picture'] = None

        # Serialize and save directly
        serializer = ActivitySerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET', 'PUT', 'DELETE'])
def activity_detail(request, pk):
    try:
        activity = Activity.objects.get(pk=pk)
    except Activity.DoesNotExist:
        return Response({'detail': 'Activity not found.'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = ActivitySerializer(activity)
        return Response(serializer.data)

    elif request.method == 'PUT':
        data = request.data.copy()

        # Handle image upload
        if request.FILES.get('picture'):
            image = request.FILES.get('picture')
            AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
            AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
            AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
            
            s3 = boto3.client('s3', aws_access_key_id=AWS_ACCESS_KEY_ID, aws_secret_access_key=AWS_SECRET_ACCESS_KEY)

            name_part = (
                data.get('plant_name') or
                data.get('field_produce') or
                "activity"
            ).replace(" ", "_")

            date_str = data.get('date') or datetime.now().strftime('%Y%m%d')
            filename = f"{date_str}-{name_part}.jpg"
            
            s3_key = f"activity_images/{filename}"
            try:
                s3.upload_fileobj(image, AWS_STORAGE_BUCKET_NAME, s3_key, ExtraArgs={'ContentType': image.content_type})
                image_url = f"https://{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/{s3_key}"
                data['picture'] = image_url
            except Exception as e:
                print(f"Error uploading to S3: {e}")
                data['picture'] = None

        serializer = ActivitySerializer(activity, data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        activity.delete()
        return Response({'detail': 'Activity deleted successfully.'}, status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
def activity_types(request):
    return Response(ACTIVITY_TYPES)

@api_view(['POST'])
def activity_upload_image(request):
    activity_id = request.data.get('activity_id')
    image = request.FILES.get('picture')

    if not activity_id or not image:
        return Response(
            {"detail": _("Activity ID and picture are required.")},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        activity = Activity.objects.get(id=activity_id)

        # Upload image to S3
        AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
        AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
        AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
        
        s3 = boto3.client('s3', aws_access_key_id=AWS_ACCESS_KEY_ID, aws_secret_access_key=AWS_SECRET_ACCESS_KEY)

        name_part = (
            activity.plant_name or
            activity.field_produce or
            "activity"
        ).replace(" ", "_")

        date_str = activity.date.strftime('%Y%m%d') if activity.date else datetime.now().strftime('%Y%m%d')
        filename = f"{date_str}-{name_part}.jpg"
        
        s3_key = f"activity_images/{filename}"
        s3.upload_fileobj(image, AWS_STORAGE_BUCKET_NAME, s3_key, ExtraArgs={'ContentType': image.content_type})
        
        image_url = f"https://{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/{s3_key}"

        activity.picture = image_url
        activity.save()

        return Response(
            {"detail": _("Image uploaded successfully."), "image_url": image_url},
            status=status.HTTP_201_CREATED
        )

    except Activity.DoesNotExist:
        return Response({"detail": _("Activity not found.")}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({"detail": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
