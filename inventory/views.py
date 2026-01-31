from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import InventoryItem
from .serializers import InventoryItemSerializer
from farms.models import Farm
from django.db.models import Q
from users.views import ContactPagination

@api_view(['GET', 'POST'])
def inventory_list(request, farm_id):
    try:
        farm = Farm.objects.get(pk=farm_id)
    except Farm.DoesNotExist:
        return Response({'error': 'Farm not found'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        # Filter parameters
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        inventory_type = request.query_params.get('type')  # consumable or non_consumable
        status_filter = request.query_params.get('status')  # active, inactive, damaged

        # Search and additional filters
        search_query = request.query_params.get('search')
        ordering = request.query_params.get('ordering', '-date_acquired')

        items = InventoryItem.objects.filter(farm=farm)

        # Apply filters
        if start_date:
            items = items.filter(date_acquired__gte=start_date)
        if end_date:
            items = items.filter(date_acquired__lte=end_date)
        if inventory_type:
            items = items.filter(inventory_type=inventory_type)
        if status_filter:
            items = items.filter(status=status_filter)

        # Search across multiple fields
        if search_query:
            items = items.filter(
                Q(name__icontains=search_query) |
                Q(sku_id__icontains=search_query) |
                Q(brand_model__icontains=search_query) |
                Q(serial_number__icontains=search_query) |
                Q(remark__icontains=search_query)
            )

        # Apply ordering
        valid_ordering_fields = [
            'name', '-name', 'sku_id', '-sku_id', 'date_acquired', '-date_acquired',
            'quantity', '-quantity', 'status', '-status', 'id', '-id'
        ]
        if ordering in valid_ordering_fields:
            items = items.order_by(ordering)
        else:
            items = items.order_by('-date_acquired', '-id')

        # Apply pagination
        paginator = ContactPagination()
        page = paginator.paginate_queryset(items, request)
        if page is not None:
            serializer = InventoryItemSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        # Fallback if pagination is disabled
        serializer = InventoryItemSerializer(items, many=True)
        return Response(serializer.data)

    elif request.method == 'POST':
        data = request.data.copy()
        data['farm'] = farm.id

        serializer = InventoryItemSerializer(data=data)
        if serializer.is_valid():
            item = serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'DELETE'])
def inventory_detail(request, pk):
    try:
        item = InventoryItem.objects.get(pk=pk)
    except InventoryItem.DoesNotExist:
        return Response({'error': 'Inventory item not found'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = InventoryItemSerializer(item)
        return Response(serializer.data)

    elif request.method == 'PUT':
        data = request.data.copy()
        data['farm'] = item.farm.id

        serializer = InventoryItemSerializer(item, data=data)
        if serializer.is_valid():
            updated_item = serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
