from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from .models import Farm, FarmUser, FarmImage, FarmMaintenance
from .serializers import FarmSerializer, FarmUserSerializer, FarmImageSerializer, FarmMaintenanceSerializer
import boto3
import os
from users.models import CustomUser
from django.db.models import Sum

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_farm_users(request, farm_id):
    farm = get_object_or_404(Farm, pk=farm_id)
    farm_users = FarmUser.objects.filter(farm=farm)
    serializer = FarmUserSerializer(farm_users, many=True)
    return Response(serializer.data)


AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')

def upload_to_s3(image):
    s3 = boto3.client(
        's3',
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY
    )
    file_name = image.name
    s3.upload_fileobj(image, AWS_STORAGE_BUCKET_NAME, file_name)
    return f"https://{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/{file_name}"

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_farms(request):
    """
    List all farms with pagination, search, and filter support.
    """
    page = request.query_params.get('page', None)
    page_size = request.query_params.get('page_size', None)
    search = request.query_params.get('search', None)
    city = request.query_params.get('city', None)
    state = request.query_params.get('state', None)
    ownership_type = request.query_params.get('ownership_type', None)
    ordering = request.query_params.get('ordering', '-created_at')

    # Filter out soft-deleted farms
    farms = Farm.objects.filter(is_deleted=False)

    # Apply search filter (search in name, short_name, city, state)
    if search:
        from django.db.models import Q
        farms = farms.filter(
            Q(name__icontains=search) |
            Q(short_name__icontains=search) |
            Q(city__icontains=search) |
            Q(state__icontains=search)
        )

    # Apply field-specific filters
    if city:
        farms = farms.filter(city__icontains=city)
    if state:
        farms = farms.filter(state__icontains=state)
    if ownership_type:
        farms = farms.filter(ownership_type=ownership_type)

    # Apply ordering
    farms = farms.order_by(ordering)

    # If pagination params provided, return paginated response
    if page and page_size:
        paginator = PageNumberPagination()
        paginator.page_size = int(page_size)
        paginated_farms = paginator.paginate_queryset(farms, request)
        serializer = FarmSerializer(paginated_farms, many=True)
        return paginator.get_paginated_response(serializer.data)

    # Otherwise return all farms (backward compatibility)
    serializer = FarmSerializer(farms, many=True)
    return Response({"farms": serializer.data}, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def view_farm_by_id(request, farm_id):
    if request.user.role != 'admin':
        return Response({'error': 'You are not authorized to view farm details.'}, status=status.HTTP_403_FORBIDDEN)

    try:
        farm = Farm.objects.get(id=farm_id, is_deleted=False)
    except Farm.DoesNotExist:
        return Response({'error': 'Farm not found.'}, status=status.HTTP_404_NOT_FOUND)

    farm_serializer = FarmSerializer(farm)

    # Get associated users
    farm_users = FarmUser.objects.filter(farm=farm).select_related('user')
    farm_users_data = [
        {
            "id": fu.user.id,
            "first_name": fu.user.first_name,
            "last_name": fu.user.last_name,
            "email": fu.user.email,
            "role": fu.role,
            "assigned_at": fu.assigned_at,
        }
        for fu in farm_users
    ]

    return Response({
        "farm": farm_serializer.data,
        "users": farm_users_data,
    }, status=status.HTTP_200_OK)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_farm(request):
    """
    Create a new farm (Admin only).
    """
    if request.user.role != 'admin':
        return Response({'error': 'You are not authorized to create a farm.'}, status=status.HTTP_403_FORBIDDEN)

    # Check for duplicate farm name
    name = request.data.get('name', '').strip()
    short_name = request.data.get('short_name', '').strip()

    if name and Farm.objects.filter(name__iexact=name, is_deleted=False).exists():
        return Response({'error': 'A farm with this name already exists.'}, status=status.HTTP_400_BAD_REQUEST)

    if short_name and Farm.objects.filter(short_name__iexact=short_name, is_deleted=False).exists():
        return Response({'error': 'A farm with this short name already exists.'}, status=status.HTTP_400_BAD_REQUEST)

    serializer = FarmSerializer(data=request.data)
    if serializer.is_valid():
        farm = serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_farm(request, farm_id):
    """
    Update farm details (Admin only).
    """
    if request.user.role != 'admin':
        return Response({'error': 'You are not authorized to update a farm.'}, status=status.HTTP_403_FORBIDDEN)

    try:
        farm = Farm.objects.get(id=farm_id, is_deleted=False)
    except Farm.DoesNotExist:
        return Response({'error': 'Farm not found.'}, status=status.HTTP_404_NOT_FOUND)

    # Check for duplicate farm name (excluding current farm)
    name = request.data.get('name', '').strip()
    short_name = request.data.get('short_name', '').strip()

    if name and Farm.objects.filter(name__iexact=name, is_deleted=False).exclude(id=farm_id).exists():
        return Response({'error': 'A farm with this name already exists.'}, status=status.HTTP_400_BAD_REQUEST)

    if short_name and Farm.objects.filter(short_name__iexact=short_name, is_deleted=False).exclude(id=farm_id).exists():
        return Response({'error': 'A farm with this short name already exists.'}, status=status.HTTP_400_BAD_REQUEST)

    serializer = FarmSerializer(farm, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_farm(request, farm_id):
    """
    Soft delete a farm (Admin only) - marks farm as deleted and removes associated users.
    """
    if request.user.role != 'admin':
        return Response({'error': 'You are not authorized to delete a farm.'}, status=status.HTTP_403_FORBIDDEN)

    try:
        farm = Farm.objects.get(id=farm_id, is_deleted=False)
    except Farm.DoesNotExist:
        return Response({'error': 'Farm not found.'}, status=status.HTTP_404_NOT_FOUND)

    # Soft delete the farm and remove all associated users
    farm.soft_delete()
    return Response({"message": "Farm deleted successfully."}, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def assign_user_to_farm(request):
    """
    Assign a user to a farm with a specific role (Admin only).
    """
    if request.user.role != 'admin':
        return Response({'error': 'You are not authorized to assign users to a farm.'}, status=status.HTTP_403_FORBIDDEN)

    farm_id = request.data.get("farm_id")
    user_id = request.data.get("user_id")
    role = request.data.get("role", "worker")  # Default role is 'worker'

    if not farm_id or not user_id or role not in ['owner', 'manager', 'worker']:
        return Response({'error': 'Valid farm_id, user_id, and role are required.'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        farm = Farm.objects.get(id=farm_id)
        user = CustomUser.objects.get(id=user_id)
        farm_user, created = FarmUser.objects.get_or_create(farm=farm, user=user, defaults={"role": role})

        if not created:
            return Response({'error': 'User is already assigned to this farm.'}, status=status.HTTP_400_BAD_REQUEST)

        return Response({'message': f'User {user.username} assigned to {farm.name} as {role} successfully.'}, status=status.HTTP_200_OK)

    except Farm.DoesNotExist:
        return Response({'error': 'Farm not found.'}, status=status.HTTP_404_NOT_FOUND)
    except CustomUser.DoesNotExist:
        return Response({'error': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
    except IntegrityError:
        return Response({'error': 'User is already assigned to this farm.'}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def unassign_user_from_farm(request):
    """
    Remove a user from a farm (Admin only).
    """
    if request.user.role != 'admin':
        return Response({'error': 'You are not authorized to unassign users from a farm.'}, status=status.HTTP_403_FORBIDDEN)

    farm_id = request.data.get("farm_id")
    user_id = request.data.get("user_id")

    if not farm_id or not user_id:
        return Response({'error': 'Both farm_id and user_id are required.'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        farm_user = FarmUser.objects.get(farm_id=farm_id, user_id=user_id)
        farm_user.delete()
        return Response({'message': 'User unassigned successfully.'}, status=status.HTTP_200_OK)

    except FarmUser.DoesNotExist:
        return Response({'error': 'User is not assigned to this farm.'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def farm_image_list(request, farm_id):
    if request.method == 'GET':
        images = FarmImage.objects.filter(farm_id=farm_id)
        serializer = FarmImageSerializer(images, many=True)
        return Response(serializer.data)
    elif request.method == 'POST':
        #serializer = FarmImageSerializer(data=request.data)
        #if serializer.is_valid():
        image = request.FILES.get('image')
        if image:
            image_url = upload_to_s3(image)
            farm_image = FarmImage.objects.create(farm_id=farm_id, image=image_url)
            return Response({"id": farm_image.id, "image": image_url}, status=status.HTTP_201_CREATED)
        else:
            return Response({"error": "No image provided"}, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def farm_image_detail(request, farm_id, pk):
    try:
        image = FarmImage.objects.get(pk=pk, farm_id=farm_id)
    except FarmImage.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = FarmImageSerializer(image)
        return Response(serializer.data)

    elif request.method == 'PUT':
        serializer = FarmImageSerializer(image, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        image.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def farm_plant_user_count(request, farm_id):
    try:
        farm = Farm.objects.get(id=farm_id, is_deleted=False)
    except Farm.DoesNotExist:
        return Response({'error': 'Farm not found.'}, status=status.HTTP_404_NOT_FOUND)

    # Count associated users
    user_count = FarmUser.objects.filter(farm=farm).count()

    # Sum of plant counts from Plantation activities
    from activity.models import Activity
    total_plants = Activity.objects.filter(
        farm=farm,
        activity_type='Plantation'
    ).aggregate(total=Sum('no_of_plants'))['total'] or 0

    return Response({
        'farm_id': farm.id,
        'farm_name': farm.name,
        'user_count': user_count,
        'total_plants': total_plants,
    }, status=status.HTTP_200_OK)

# Farm Maintenance Views
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def farm_maintenance_list(request, farm_id):
    """
    List all maintenance records for a farm or create a new one.
    """
    farm = get_object_or_404(Farm, pk=farm_id, is_deleted=False)

    if request.method == 'GET':
        maintenance_type = request.query_params.get('maintenance_type')
        is_completed = request.query_params.get('is_completed')
        ordering = request.query_params.get('ordering', '-maintenance_date')

        queryset = FarmMaintenance.objects.filter(farm=farm)

        if maintenance_type:
            queryset = queryset.filter(maintenance_type=maintenance_type)

        if is_completed is not None:
            queryset = queryset.filter(is_completed=is_completed.lower() == 'true')

        # Apply ordering
        valid_ordering_fields = [
            'maintenance_date', '-maintenance_date',
            'next_maintenance_date', '-next_maintenance_date',
            'maintenance_type', '-maintenance_type',
            'created_at', '-created_at'
        ]
        if ordering in valid_ordering_fields:
            queryset = queryset.order_by(ordering)

        # Pagination
        paginator = PageNumberPagination()
        paginator.page_size = 10
        page = paginator.paginate_queryset(queryset, request)

        if page is not None:
            serializer = FarmMaintenanceSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        serializer = FarmMaintenanceSerializer(queryset, many=True)
        return Response(serializer.data)

    elif request.method == 'POST':
        data = request.data.copy()
        data['farm'] = farm.id
        serializer = FarmMaintenanceSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def farm_maintenance_detail(request, farm_id, pk):
    """
    Retrieve, update or delete a maintenance record.
    """
    farm = get_object_or_404(Farm, pk=farm_id, is_deleted=False)
    maintenance = get_object_or_404(FarmMaintenance, pk=pk, farm=farm)

    if request.method == 'GET':
        serializer = FarmMaintenanceSerializer(maintenance)
        return Response(serializer.data)

    elif request.method == 'PUT':
        data = request.data.copy()
        data['farm'] = farm.id
        serializer = FarmMaintenanceSerializer(maintenance, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        maintenance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_maintenance_complete(request, farm_id, pk):
    """
    Mark a maintenance record as completed and optionally schedule next maintenance.
    """
    farm = get_object_or_404(Farm, pk=farm_id, is_deleted=False)
    maintenance = get_object_or_404(FarmMaintenance, pk=pk, farm=farm)

    maintenance.is_completed = True
    maintenance.save()

    # If next_maintenance_date is provided, create a new scheduled maintenance
    next_date = request.data.get('next_maintenance_date')
    if next_date:
        new_maintenance = FarmMaintenance.objects.create(
            farm=farm,
            maintenance_type=maintenance.maintenance_type,
            maintenance_date=next_date,
            next_maintenance_date=request.data.get('following_maintenance_date'),
            description=request.data.get('description', ''),
            vendor=maintenance.vendor,
            vendor_contact=maintenance.vendor_contact,
            is_completed=False
        )
        return Response({
            'message': 'Maintenance marked as complete and next maintenance scheduled',
            'completed': FarmMaintenanceSerializer(maintenance).data,
            'scheduled': FarmMaintenanceSerializer(new_maintenance).data
        })

    return Response({
        'message': 'Maintenance marked as complete',
        'data': FarmMaintenanceSerializer(maintenance).data
    })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def farm_maintenance_summary(request, farm_id):
    """
    Get summary of upcoming and overdue maintenance for a farm.
    """
    from datetime import date
    farm = get_object_or_404(Farm, pk=farm_id, is_deleted=False)
    today = date.today()

    summary = {}
    maintenance_types = ['electricity', 'cctv', 'borewell', 'water_tank']

    for mtype in maintenance_types:
        # Get latest completed maintenance
        latest_completed = FarmMaintenance.objects.filter(
            farm=farm,
            maintenance_type=mtype,
            is_completed=True
        ).order_by('-maintenance_date').first()

        # Get upcoming scheduled maintenance
        upcoming = FarmMaintenance.objects.filter(
            farm=farm,
            maintenance_type=mtype,
            is_completed=False,
            maintenance_date__gte=today
        ).order_by('maintenance_date').first()

        # Get overdue maintenance
        overdue = FarmMaintenance.objects.filter(
            farm=farm,
            maintenance_type=mtype,
            is_completed=False,
            maintenance_date__lt=today
        ).order_by('maintenance_date').first()

        summary[mtype] = {
            'last_maintenance': FarmMaintenanceSerializer(latest_completed).data if latest_completed else None,
            'upcoming_maintenance': FarmMaintenanceSerializer(upcoming).data if upcoming else None,
            'overdue_maintenance': FarmMaintenanceSerializer(overdue).data if overdue else None
        }

    return Response(summary)
