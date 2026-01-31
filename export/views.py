"""
Unified Excel Export API
Returns JSON data for frontend to generate Excel files.
"""
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from datetime import datetime

# Import models
from users.models import CustomUser, Contact
from farms.models import Farm
from tasks.models import Task
from activity.models import Activity
from dailylog.models import DailyLog
from transactions.models import Transaction
from inventory.models import InventoryItem


def format_date(date_val):
    """Format date for export."""
    if not date_val:
        return ''
    if isinstance(date_val, datetime):
        return date_val.strftime('%Y-%m-%d %H:%M:%S')
    return str(date_val)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_data(request):
    """
    Unified export endpoint for all entities.
    Returns JSON data for frontend Excel generation.

    Query Parameters:
    - entity: users, contacts, farms, tasks, activities, daily-logs, transactions, inventory
    - start_date: Filter start date (optional)
    - end_date: Filter end date (optional)
    - Additional filters based on entity type
    """
    entity_type = request.GET.get('entity')

    if not entity_type:
        return JsonResponse({'error': 'Entity type is required'}, status=400)

    try:
        # Route to appropriate export function
        if entity_type == 'users':
            data = export_users(request)
        elif entity_type == 'contacts':
            data = export_contacts(request)
        elif entity_type == 'farms':
            data = export_farms(request)
        elif entity_type == 'tasks':
            data = export_tasks(request)
        elif entity_type == 'activities':
            data = export_activities(request)
        elif entity_type == 'daily-logs':
            data = export_daily_logs(request)
        elif entity_type == 'transactions':
            data = export_transactions(request)
        elif entity_type == 'inventory':
            data = export_inventory(request)
        else:
            return JsonResponse({'error': f'Invalid entity type: {entity_type}'}, status=400)

        return JsonResponse(data, safe=False)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def export_users(request):
    """Export users data as JSON."""
    users = CustomUser.objects.all()

    data = []
    for user in users:
        data.append({
            'ID': user.id,
            'First Name': user.first_name,
            'Last Name': user.last_name,
            'Email': user.email,
            'Role': user.role,
            'Status': 'Active' if user.is_active else 'Inactive',
            'Contact 1': user.contact1 if hasattr(user, 'contact1') else '',
            'Contact 2': user.contact2 if hasattr(user, 'contact2') else '',
            'Identity Number': user.identity_number if hasattr(user, 'identity_number') else '',
            'Date of Joining': format_date(user.date_of_joining) if hasattr(user, 'date_of_joining') else '',
            'Created At': format_date(user.date_joined) if hasattr(user, 'date_joined') else ''
        })

    return data


def export_contacts(request):
    """Export contacts data as JSON."""
    contacts = Contact.objects.all()

    data = []
    for contact in contacts:
        data.append({
            'ID': contact.id,
            'First Name': contact.first_name,
            'Last Name': contact.last_name,
            'Company': contact.company or '',
            'Phone 1': contact.phone1,
            'Phone 2': contact.phone2 or '',
            'Email': contact.email or '',
            'City': contact.city,
            'State': contact.state,
            'Country': contact.country,
            'Tags': ', '.join(contact.tags) if contact.tags else '',
            'Created At': format_date(contact.created_at)
        })

    return data


def export_farms(request):
    """Export farms data as JSON."""
    farms = Farm.objects.all()

    data = []
    for farm in farms:
        data.append({
            'ID': farm.id,
            'Name': farm.name,
            'Short Name': farm.short_name if hasattr(farm, 'short_name') else '',
            'City': farm.city if hasattr(farm, 'city') else '',
            'State': farm.state if hasattr(farm, 'state') else '',
            'Area': farm.area if hasattr(farm, 'area') else '',
            'Area Unit': farm.area_unit if hasattr(farm, 'area_unit') else '',
            'Has Electricity': 'Yes' if hasattr(farm, 'has_electricity') and farm.has_electricity else 'No',
            'Plus Code': farm.plus_code if hasattr(farm, 'plus_code') else '',
            'Created At': format_date(farm.created_at)
        })

    return data


def export_tasks(request):
    """Export tasks data as JSON."""
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    farm_id = request.GET.get('farm')

    tasks = Task.objects.select_related('assigned_to', 'farm').all()

    if start_date:
        tasks = tasks.filter(due_date__gte=start_date)
    if end_date:
        tasks = tasks.filter(due_date__lte=end_date)
    if farm_id:
        tasks = tasks.filter(farm_id=farm_id)

    data = []
    for task in tasks:
        assigned_to_name = ''
        if hasattr(task, 'assigned_to') and task.assigned_to:
            assigned_to_name = f"{task.assigned_to.first_name} {task.assigned_to.last_name}"

        farm_name = task.farm.name if hasattr(task, 'farm') and task.farm else ''

        data.append({
            'ID': task.id,
            'Task': task.task,
            'Status': task.status,
            'Priority': task.priority,
            'Due Date': format_date(task.due_date),
            'Assigned To': assigned_to_name,
            'Farm': farm_name,
            'Remark': task.remark if hasattr(task, 'remark') else '',
            'Completed At': format_date(task.completed_at) if hasattr(task, 'completed_at') else '',
            'Created At': format_date(task.created_at)
        })

    return data


def export_activities(request):
    """Export activities data as JSON."""
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    farm_id = request.GET.get('farm_id')

    activities = Activity.objects.select_related('farm').all()

    if start_date:
        activities = activities.filter(date__gte=start_date)
    if end_date:
        activities = activities.filter(date__lte=end_date)
    if farm_id:
        activities = activities.filter(farm_id=farm_id)

    data = []
    for activity in activities:
        farm_name = activity.farm.name if hasattr(activity, 'farm') and activity.farm else ''

        data.append({
            'ID': activity.id,
            'Activity Type': activity.activity_type if hasattr(activity, 'activity_type') else '',
            'Date': format_date(activity.date) if hasattr(activity, 'date') else '',
            'Farm': farm_name,
            'Field': activity.field if hasattr(activity, 'field') else '',
            'Crop': activity.crop if hasattr(activity, 'crop') else '',
            'Area': activity.area if hasattr(activity, 'area') else '',
            'Remarks': activity.remarks if hasattr(activity, 'remarks') else '',
            'Created At': format_date(activity.created_at)
        })

    return data


def export_daily_logs(request):
    """Export daily logs data as JSON."""
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    farm_id = request.GET.get('farm_id')

    logs = DailyLog.objects.select_related('farm').all()

    if start_date:
        logs = logs.filter(date__gte=start_date)
    if end_date:
        logs = logs.filter(date__lte=end_date)
    if farm_id:
        logs = logs.filter(farm_id=farm_id)

    data = []
    for log in logs:
        farm_name = log.farm.name if hasattr(log, 'farm') and log.farm else ''
        attachments_count = len(log.attachments) if hasattr(log, 'attachments') and log.attachments else 0

        data.append({
            'ID': log.id,
            'Date': format_date(log.date),
            'Farm': farm_name,
            'Remark': log.remark if hasattr(log, 'remark') else '',
            'Attachments Count': attachments_count,
            'Created At': format_date(log.created_at)
        })

    return data


def export_transactions(request):
    """Export transactions data as JSON."""
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    trans_type = request.GET.get('type')

    transactions = Transaction.objects.all()

    if start_date:
        transactions = transactions.filter(date__gte=start_date)
    if end_date:
        transactions = transactions.filter(date__lte=end_date)
    if trans_type:
        transactions = transactions.filter(type=trans_type)

    data = []
    for trans in transactions:
        item = trans.income_item if trans.type == 'income' else trans.expense_item if hasattr(trans, 'expense_item') else ''
        buyer_vendor = trans.buyer if trans.type == 'income' else trans.vendor if hasattr(trans, 'vendor') else ''

        data.append({
            'ID': trans.id,
            'Date': format_date(trans.date),
            'Type': trans.type,
            'Category': trans.category if hasattr(trans, 'category') else '',
            'Item': item,
            'Buyer/Vendor': buyer_vendor,
            'Quantity': trans.quantity if hasattr(trans, 'quantity') else '',
            'Unit': trans.unit if hasattr(trans, 'unit') else '',
            'Amount': float(trans.amount) if hasattr(trans, 'amount') else 0,
            'Remark': trans.remark if hasattr(trans, 'remark') else '',
            'Created At': format_date(trans.created_at)
        })

    return data


def export_inventory(request):
    """Export inventory data as JSON."""
    inventory_type = request.GET.get('inventory_type')

    items = InventoryItem.objects.all()

    if inventory_type:
        items = items.filter(inventory_type=inventory_type)

    data = []
    for item in items:
        data.append({
            'ID': item.id,
            'Name': item.name,
            'Type': item.inventory_type if hasattr(item, 'inventory_type') else '',
            'SKU ID': item.sku_id if hasattr(item, 'sku_id') else '',
            'Date Acquired': format_date(item.date_acquired) if hasattr(item, 'date_acquired') else '',
            'Status': item.status if hasattr(item, 'status') else '',
            'Brand/Model': item.brand_model if hasattr(item, 'brand_model') else '',
            'Serial Number': item.serial_number if hasattr(item, 'serial_number') else '',
            'Size': item.size if hasattr(item, 'size') else '',
            'Unit': item.unit if hasattr(item, 'unit') else '',
            'Quantity': item.quantity if hasattr(item, 'quantity') else '',
            'Remark': item.remark if hasattr(item, 'remark') else ''
        })

    return data
