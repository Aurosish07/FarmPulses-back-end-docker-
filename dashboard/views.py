from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q, Count, Sum
from django.utils.timezone import now
from django.utils.dateparse import parse_date
from datetime import timedelta
from activity.models import Activity
from attendances.models import Attendance
from dailylog.models import DailyLog
from tasks.models import Task
from transactions.models import Transaction
from users.models import Contact


class DashboardPagination(PageNumberPagination):
    page_size = 5
    page_size_query_param = 'page_size'
    max_page_size = 20


@api_view(['GET'])
def dashboard_data(request, farm_id):
    try:
        from farms.models import Farm

        # Get farm instance
        try:
            farm = Farm.objects.get(id=farm_id)
        except Farm.DoesNotExist:
            return Response({'error': 'Farm not found'}, status=status.HTTP_404_NOT_FOUND)

        # Total staff - unique users assigned to tasks for this farm
        total_staff = Task.objects.filter(
            farm=farm_id
        ).values('assigned_to').distinct().count()

        # Total plants - sum of all plants from plantation activities
        total_plants = Activity.objects.filter(
            farm=farm_id,
            activity_type='Plantation',
            no_of_plants__isnull=False
        ).aggregate(total=Sum('no_of_plants'))['total'] or 0

        # Recent Activities (last 5)
        recent_activities = []
        recent_farm_activities = Activity.objects.filter(
            farm=farm_id
        ).order_by('-date')[:5]

        for activity in recent_farm_activities:
            recent_activities.append({
                'date': activity.date.strftime('%B %d, %Y'),
                'activity': f"{activity.activity_type}",
            })

        # Recent Tasks (last 5)
        recent_tasks = []
        tasks = Task.objects.filter(
            farm=farm_id
        ).order_by('-created_at')[:5]

        for task in tasks:
            # Get task status display
            status_display = {
                'to_be_started': 'Pending',
                'wip': 'In Progress',
                'completed': 'Completed'
            }.get(task.status, task.status)

            recent_tasks.append({
                'task': task.task[:50] + '...' if len(task.task) > 50 else task.task,
                'priority': task.priority.title(),
                'status': status_display,
                'due_date': task.due_date.strftime('%b %d') if task.due_date else 'No due date'
            })

        # Maintenance dates from FarmMaintenance records
        from farms.models import FarmMaintenance
        from datetime import date

        today = date.today()

        # Get last completed maintenance and next due maintenance for each type
        def get_maintenance_info(maintenance_type):
            # Last completed maintenance
            last_maintenance = FarmMaintenance.objects.filter(
                farm=farm,
                maintenance_type=maintenance_type,
                is_completed=True
            ).order_by('-maintenance_date').first()

            # Next due maintenance (either from next_maintenance_date of last completed or upcoming scheduled)
            next_due = None
            if last_maintenance and last_maintenance.next_maintenance_date:
                next_due = last_maintenance.next_maintenance_date
            else:
                # Check for scheduled future maintenance
                upcoming = FarmMaintenance.objects.filter(
                    farm=farm,
                    maintenance_type=maintenance_type,
                    is_completed=False,
                    next_maintenance_date__isnull=False
                ).order_by('next_maintenance_date').first()
                if upcoming:
                    next_due = upcoming.next_maintenance_date

            return {
                'last_date': last_maintenance.maintenance_date.strftime('%b %d, %Y') if last_maintenance else 'Not recorded',
                'next_date': next_due.strftime('%b %d, %Y') if next_due else 'Not scheduled'
            }

        cctv_info = get_maintenance_info('cctv')
        borewell_info = get_maintenance_info('borewell')
        water_tank_info = get_maintenance_info('water_tank')
        electricity_info = get_maintenance_info('electricity')

        # Compile dashboard data
        dashboard_data = {
            'stats': {
                'total_staff': total_staff,
                'total_plants': total_plants,
            },
            'recent_activities': recent_activities,
            'recent_tasks': recent_tasks,
            'maintenance': {
                'cctv': cctv_info,
                'borewell': borewell_info,
                'water_tank': water_tank_info,
                'electricity': electricity_info,
            },
        }

        return Response(dashboard_data, status=status.HTTP_200_OK)

    except Exception as e:
        import traceback
        print(f"Dashboard error: {str(e)}")
        print(traceback.format_exc())
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def dashboard_stats(request, farm_id):
    """Separate endpoint for just stats if needed"""
    try:
        today = now().date()
        last_30_days = today - timedelta(days=30)
        
        stats = {
            'total_visitors': Contact.objects.count(),
            'daily_logs_count': DailyLog.objects.filter(
                farm=farm_id, date__gte=last_30_days
            ).count(),
            'pending_tasks_count': Task.objects.filter(
                farm=farm_id, status__in=['to_be_started', 'wip']
            ).count(),
            'completed_tasks_count': Task.objects.filter(
                farm=farm_id, status='completed'
            ).count(),
            'total_income': Transaction.objects.filter(
                farm=farm_id, type='income'
            ).aggregate(total=Sum('amount'))['total'] or 0,
            'total_expense': Transaction.objects.filter(
                farm=farm_id, type='expense'
            ).aggregate(total=Sum('amount'))['total'] or 0,
        }
        
        return Response(stats, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def dashboard_charts(request, farm_id):
    try:
        today = now().date()
        last_12_months = today - timedelta(days=365)
        last_30_days = today - timedelta(days=30)
        
        # Monthly transactions for the last 12 months
        monthly_transactions = []
        for i in range(12):
            # Get the first day of the month, i months ago
            if today.month - i > 0:
                month_start = today.replace(day=1, month=today.month - i)
            else:
                # Handle year rollover
                month_start = today.replace(day=1, month=12 + today.month - i, year=today.year - 1)
            
            # Get the last day of that month
            if month_start.month == 12:
                month_end = month_start.replace(day=31)
            else:
                next_month = month_start.replace(month=month_start.month + 1)
                month_end = next_month - timedelta(days=1)
            
            income = Transaction.objects.filter(
                farm=farm_id,
                type='income',
                date__range=[month_start, month_end]
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            expense = Transaction.objects.filter(
                farm=farm_id,
                type='expense',
                date__range=[month_start, month_end]
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            monthly_transactions.append({
                'month': month_start.strftime('%b %Y'),
                'income': float(income),
                'expense': float(expense),
                'profit': float(income - expense)
            })
        
        monthly_transactions.reverse()
        
        # Task status distribution
        task_status = Task.objects.filter(farm=farm_id).values('status').annotate(
            count=Count('status')
        )
        
        status_mapping = {
            'to_be_started': 'To Be Started',
            'wip': 'In Progress',
            'completed': 'Completed'
        }
        
        status_colors = {
            'to_be_started': '#ef4444',
            'wip': '#f59e0b',
            'completed': '#10b981'
        }
        
        task_distribution = [
            {
                'name': status_mapping.get(item['status'], item['status']),
                'value': item['count'],
                'color': status_colors.get(item['status'], '#8884d8')
            }
            for item in task_status
        ]
        
        # Activity types in last 30 days
        activity_types = Activity.objects.filter(
            farm=farm_id,
            created_at__date__gte=last_30_days
        ).values('activity_type').annotate(
            count=Count('activity_type')
        )
        
        activity_colors = {
            'Plantation': '#10b981',
            'Harvest': '#f59e0b',
            'Watering': '#3b82f6',
            'Crop Protection': '#ef4444',
            'Nutrient Management': '#8b5cf6',
        }
        
        activity_distribution = [
            {
                'name': item['activity_type'],
                'value': item['count'],
                'color': activity_colors.get(item['activity_type'], '#8884d8')
            }
            for item in activity_types
        ]
        
        # Weekly daily logs (last 8 weeks)
        weekly_logs = []
        for i in range(8):
            # Calculate week start (Monday) for i weeks ago
            week_start = today - timedelta(days=today.weekday() + 7*i)
            week_end = week_start + timedelta(days=6)
            
            logs_count = DailyLog.objects.filter(
                farm=farm_id,
                date__range=[week_start, week_end]
            ).count()
            
            weekly_logs.append({
                'week': f'Week {8-i}',  # Week 1 is most recent
                'logs': logs_count
            })
        
        weekly_logs.reverse()
        
        # Transaction categories (top 10)
        transaction_categories = Transaction.objects.filter(
            farm=farm_id
        ).values('category').annotate(
            total_amount=Sum('amount'),
            count=Count('id')
        ).order_by('-total_amount')[:10]
        
        category_data = [
            {
                'category': item['category'] or 'Uncategorized',
                'amount': float(item['total_amount']),
                'transactions': item['count']
            }
            for item in transaction_categories
        ]
        
        chart_data = {
            'monthly_transactions': monthly_transactions,
            'task_distribution': task_distribution,
            'activity_distribution': activity_distribution,
            'weekly_logs': weekly_logs,
            'category_breakdown': category_data
        }
        
        return Response(chart_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        import traceback
        print(f"Dashboard charts error: {str(e)}")
        print(traceback.format_exc())
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
