from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework import status
from django.utils.dateparse import parse_date
from .serializers import TaskSerializer
from .models import Task
from django.utils import timezone
from django.db.models import Q

class TaskPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100

@api_view(['GET', 'POST'])
def task_list(request):
    if request.method == 'GET':
        farm_id = request.query_params.get('farm')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        # Additional filtering parameters
        status_filter = request.query_params.get('status')
        priority_filter = request.query_params.get('priority')
        assigned_to_filter = request.query_params.get('assigned_to')
        search_query = request.query_params.get('search')
        ordering = request.query_params.get('ordering', '-created_at')

        tasks = Task.objects.all()

        if farm_id:
            tasks = tasks.filter(farm_id=farm_id)

        if start_date:
            tasks = tasks.filter(created_at__date__gte=parse_date(start_date))

        if end_date:
            tasks = tasks.filter(created_at__date__lte=parse_date(end_date))

        # Additional filters to match your frontend
        if status_filter:
            tasks = tasks.filter(status=status_filter)
        
        if priority_filter:
            tasks = tasks.filter(priority=priority_filter)
        
        if assigned_to_filter:
            tasks = tasks.filter(assigned_to_id=assigned_to_filter)
        
        # Search functionality
        if search_query:
            tasks = tasks.filter(
                Q(task__icontains=search_query) | 
                Q(remark__icontains=search_query)
            )

        # Apply ordering
        valid_ordering_fields = [
            'created_at', '-created_at', 'task', '-task', 
            'priority', '-priority', 'due_date', '-due_date',
            'status', '-status', 'completed_at', '-completed_at',
            'assigned_to', '-assigned_to'
        ]
        if ordering in valid_ordering_fields:
            tasks = tasks.order_by(ordering)
        else:
            tasks = tasks.order_by('-created_at')

        # Apply pagination
        paginator = TaskPagination()
        page = paginator.paginate_queryset(tasks, request)
        if page is not None:
            serializer = TaskSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        # Fallback if pagination is disabled
        serializer = TaskSerializer(tasks, many=True)
        return Response(serializer.data)

    elif request.method == 'POST':
        serializer = TaskSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET', 'PUT', 'DELETE'])
def task_detail(request, pk):
    try:
        task = Task.objects.get(pk=pk)
    except Task.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = TaskSerializer(task)
        return Response(serializer.data)

    elif request.method == 'PUT':
        old_status = task.status
        serializer = TaskSerializer(task, data=request.data)
        if serializer.is_valid():
            updated_task = serializer.save()

            if old_status != 'completed' and updated_task.status == 'completed':
                updated_task.completed_at = timezone.now().date()
                updated_task.save(update_fields=['completed_at'])

            return Response(TaskSerializer(updated_task).data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        task.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
