from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .models import Attendance
from .serializers import AttendanceSerializer
from datetime import datetime, date
from calendar import monthrange
from farms.models import FarmUser

@api_view(['GET', 'POST'])
@permission_classes([IsAdminUser])
def attendance_list_create(request):
    if request.method == 'GET':
        attendances = Attendance.objects.all()
        serializer = AttendanceSerializer(attendances, many=True)
        return Response(serializer.data)

    elif request.method == 'POST':
        serializer = AttendanceSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAdminUser])
def attendance_detail(request, pk):
    try:
        attendance = Attendance.objects.get(pk=pk)
    except Attendance.DoesNotExist:
        return Response({'detail': 'Attendance not found.'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = AttendanceSerializer(attendance)
        return Response(serializer.data)

    elif request.method == 'PUT':
        serializer = AttendanceSerializer(attendance, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        attendance.delete()
        return Response({'detail': 'Attendance deleted successfully.'}, status=status.HTTP_204_NO_CONTENT)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_monthly_attendance(request):
    """
    Get current user's attendance for a specific month
    Query params:
    - month: 1-12 (default: current month)
    - year: YYYY (default: current year)
    - farm_id: specific farm (optional, if user belongs to multiple farms)
    """
    
    # Get query parameters
    current_date = date.today()
    month = int(request.GET.get('month', current_date.month))
    year = int(request.GET.get('year', current_date.year))
    farm_id = request.GET.get('farm_id')
    
    # Validate month
    if month < 1 or month > 12:
        return Response(
            {'error': 'Month must be between 1 and 12'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Get user's farm associations
        farm_users = FarmUser.objects.filter(user=request.user)
        
        if farm_id:
            farm_users = farm_users.filter(farm_id=farm_id)
        
        if not farm_users.exists():
            return Response(
                {'error': 'User not associated with any farm'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get first and last day of the month
        first_day = date(year, month, 1)
        last_day = date(year, month, monthrange(year, month)[1])
        
        # Query attendances for the month
        attendances = Attendance.objects.filter(
            farm_user__in=farm_users,
            date__gte=first_day,
            date__lte=last_day
        ).order_by('date')
        
        # Serialize the data
        serializer = AttendanceSerializer(attendances, many=True)
        
        # Calculate summary statistics
        total_days = (last_day - first_day).days + 1
        working_days = sum(1 for d in range(total_days) 
                          if date(year, month, d + 1).weekday() < 6)  # Monday=0, Sunday=6
        
        present_days = attendances.filter(
            attendance_type__in=['full_day', 'half_day', 'quarter']
        ).count()
        
        absent_days = attendances.filter(attendance_type='absent').count()
        
        # Days without any attendance record (assume working days)
        recorded_days = attendances.count()
        unrecorded_days = max(0, working_days - recorded_days)
        
        # Breakdown by attendance type
        attendance_breakdown = {
            'full_day': attendances.filter(attendance_type='full_day').count(),
            'half_day': attendances.filter(attendance_type='half_day').count(),
            'quarter': attendances.filter(attendance_type='quarter').count(),
            'absent': absent_days,
            'unrecorded': unrecorded_days
        }
        
        response_data = {
            'month': month,
            'year': year,
            'total_days_in_month': total_days,
            'working_days': working_days,
            'present_days': present_days,
            'absent_days': absent_days,
            'unrecorded_days': unrecorded_days,
            'attendance_breakdown': attendance_breakdown,
            'attendances': serializer.data,
            'farms': [
                {
                    'id': fu.farm.id,
                    'name': fu.farm.name,
                    'role': fu.role if hasattr(fu, 'role') else 'Employee'
                } 
                for fu in farm_users
            ]
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': f'An error occurred: {str(e)}'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_attendance_summary(request):
    """
    Get current user's attendance summary for multiple months
    Query params:
    - months: number of past months to include (default: 6)
    - farm_id: specific farm (optional)
    """
    
    months_count = int(request.GET.get('months', 6))
    farm_id = request.GET.get('farm_id')
    
    try:
        # Get user's farm associations
        farm_users = FarmUser.objects.filter(user=request.user)
        
        if farm_id:
            farm_users = farm_users.filter(farm_id=farm_id)
        
        if not farm_users.exists():
            return Response(
                {'error': 'User not associated with any farm'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        current_date = date.today()
        summary_data = []
        
        for i in range(months_count):
            # Calculate month and year
            month = current_date.month - i
            year = current_date.year
            
            if month <= 0:
                month += 12
                year -= 1
            
            # Get first and last day of the month
            first_day = date(year, month, 1)
            last_day = date(year, month, monthrange(year, month)[1])
            
            # Query attendances for the month
            attendances = Attendance.objects.filter(
                farm_user__in=farm_users,
                date__gte=first_day,
                date__lte=last_day
            )
            
            # Calculate statistics
            total_days = (last_day - first_day).days + 1
            working_days = sum(1 for d in range(total_days) 
                              if date(year, month, d + 1).weekday() < 6)
            
            present_days = attendances.filter(
                attendance_type__in=['full_day', 'half_day', 'quarter']
            ).count()
            
            absent_days = attendances.filter(attendance_type='absent').count()
            
            month_summary = {
                'month': month,
                'year': year,
                'month_name': datetime(year, month, 1).strftime('%B'),
                'working_days': working_days,
                'present_days': present_days,
                'absent_days': absent_days,
                'attendance_percentage': round((present_days / working_days * 100) if working_days > 0 else 0, 2)
            }
            
            summary_data.append(month_summary)
        
        return Response({
            'summary': summary_data,
            'user': {
                'id': request.user.id,
                'name': f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username,
                'email': request.user.email
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': f'An error occurred: {str(e)}'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )