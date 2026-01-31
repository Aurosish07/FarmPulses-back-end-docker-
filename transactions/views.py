from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Transaction
from .serializers import TransactionSerializer
from farms.models import Farm
import os
import boto3
from django.db.models import Q
from users.views import  ContactPagination
@api_view(['GET', 'POST'])
def transaction_list(request, farm_id):
    try:
        farm = Farm.objects.get(pk=farm_id)
    except Farm.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        # Filter parameters
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        transaction_type = request.query_params.get('type')  # income or expense
        category = request.query_params.get('category')
        buyer = request.query_params.get('buyer')
        vendor = request.query_params.get('vendor')
        
        # Additional filters for enhanced functionality
        search_query = request.query_params.get('search')
        min_amount = request.query_params.get('min_amount')
        max_amount = request.query_params.get('max_amount')
        ordering = request.query_params.get('ordering', '-date')
        
        transactions = Transaction.objects.filter(farm=farm)
        
        # Apply existing filters
        if start_date:
            transactions = transactions.filter(date__gte=start_date)
        if end_date:
            transactions = transactions.filter(date__lte=end_date)
        if transaction_type:
            transactions = transactions.filter(type=transaction_type)
        if category:
            transactions = transactions.filter(category__icontains=category)
        if buyer:
            transactions = transactions.filter(buyer__icontains=buyer)
        if vendor:
            transactions = transactions.filter(vendor__icontains=vendor)
        
        # Additional filters
        if search_query:
            transactions = transactions.filter(
                Q(category__icontains=search_query) |
                Q(income_item__icontains=search_query) |
                Q(expense_item__icontains=search_query) |
                Q(buyer__icontains=search_query) |
                Q(vendor__icontains=search_query) |
                Q(remark__icontains=search_query)
            )
        
        if min_amount:
            transactions = transactions.filter(amount__gte=float(min_amount))
        if max_amount:
            transactions = transactions.filter(amount__lte=float(max_amount))
        
        # Apply ordering
        valid_ordering_fields = [
            'date', '-date', 'category', '-category', 'amount', '-amount',
            'quantity', '-quantity', 'buyer', '-buyer', 'vendor', '-vendor',
            'income_item', '-income_item', 'expense_item', '-expense_item',
            'created_at', '-created_at'
        ]
        if ordering in valid_ordering_fields:
            # Handle dynamic sorting for buyer_vendor and item fields
            if ordering in ['buyer_vendor', '-buyer_vendor']:
                if transaction_type == 'income':
                    ordering = ordering.replace('buyer_vendor', 'buyer')
                else:
                    ordering = ordering.replace('buyer_vendor', 'vendor')
            elif ordering in ['item', '-item']:
                if transaction_type == 'income':
                    ordering = ordering.replace('item', 'income_item')
                else:
                    ordering = ordering.replace('item', 'expense_item')
            
            transactions = transactions.order_by(ordering)
        else:
            # Default ordering (newest first)
            transactions = transactions.order_by('-date', '-created_at')
        
        # Apply pagination
        paginator = ContactPagination()
        page = paginator.paginate_queryset(transactions, request)
        if page is not None:
            serializer = TransactionSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        
        # Fallback if pagination is disabled
        serializer = TransactionSerializer(transactions, many=True)
        return Response(serializer.data)

    elif request.method == 'POST':
        data = request.data.dict() if hasattr(request.data, 'dict') else request.data.copy()
        data['farm'] = farm.id
        
        serializer = TransactionSerializer(data=data)
        if serializer.is_valid():
            transaction = serializer.save()

            # Handle attachment upload
            attachment_file = request.FILES.get('attachment_file')
            if attachment_file:
                AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
                AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
                AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
                s3 = boto3.client('s3', 
                                aws_access_key_id=AWS_ACCESS_KEY_ID, 
                                aws_secret_access_key=AWS_SECRET_ACCESS_KEY)

                try:
                    # Generate filename: transaction_type_farm_name_ddmmyy_id.ext
                    farm_name = farm.name.replace(' ', '_').lower()
                    date_str = transaction.date.strftime('%d%m%y')
                    ext = os.path.splitext(attachment_file.name)[1]
                    filename = f"transaction_attachments/{transaction.type}/{farm_name}_{date_str}_{transaction.id}{ext}"
                    
                    s3.upload_fileobj(
                        attachment_file, 
                        AWS_STORAGE_BUCKET_NAME, 
                        filename,
                        ExtraArgs={'ContentType': attachment_file.content_type}
                    )
                    
                    attachment_url = f"https://{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/{filename}"
                    transaction.attachment = attachment_url
                    transaction.save()
                    
                except Exception as e:
                    print(f"Error uploading to S3: {e}")
                    # You might want to return an error response here or just continue without attachment

            return Response(TransactionSerializer(transaction).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'DELETE'])
def transaction_detail(request, farm_id, pk):
    try:
        farm = Farm.objects.get(pk=farm_id)
        transaction = Transaction.objects.get(pk=pk, farm=farm)
    except Farm.DoesNotExist:
        return Response({'error': 'Farm not found'}, status=status.HTTP_404_NOT_FOUND)
    except Transaction.DoesNotExist:
        return Response({'error': 'Transaction not found'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = TransactionSerializer(transaction)
        return Response(serializer.data)

    elif request.method == 'PUT':
        data = request.data.dict() if hasattr(request.data, 'dict') else request.data.copy()
        data['farm'] = farm.id
        
        serializer = TransactionSerializer(transaction, data=data)
        if serializer.is_valid():
            updated_transaction = serializer.save()

            # Handle attachment upload for updates
            attachment_file = request.FILES.get('attachment_file')
            if attachment_file:
                AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
                AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
                AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
                s3 = boto3.client('s3', 
                                aws_access_key_id=AWS_ACCESS_KEY_ID, 
                                aws_secret_access_key=AWS_SECRET_ACCESS_KEY)

                try:
                    # Delete old attachment if exists
                    if updated_transaction.attachment:
                        old_filename = updated_transaction.attachment.split(f"{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/")[1]
                        try:
                            s3.delete_object(Bucket=AWS_STORAGE_BUCKET_NAME, Key=old_filename)
                        except Exception as delete_error:
                            print(f"Error deleting old attachment: {delete_error}")

                    # Upload new attachment
                    farm_name = farm.name.replace(' ', '_').lower()
                    date_str = updated_transaction.date.strftime('%d%m%y')
                    ext = os.path.splitext(attachment_file.name)[1]
                    filename = f"transaction_attachments/{updated_transaction.type}/{farm_name}_{date_str}_{updated_transaction.id}{ext}"
                    
                    s3.upload_fileobj(
                        attachment_file, 
                        AWS_STORAGE_BUCKET_NAME, 
                        filename,
                        ExtraArgs={'ContentType': attachment_file.content_type}
                    )
                    
                    attachment_url = f"https://{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/{filename}"
                    updated_transaction.attachment = attachment_url
                    updated_transaction.save()
                    
                except Exception as e:
                    print(f"Error uploading to S3: {e}")

            return Response(TransactionSerializer(updated_transaction).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        # Delete attachment from S3 if exists
        if transaction.attachment:
            try:
                AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
                AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
                AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
                s3 = boto3.client('s3', 
                                aws_access_key_id=AWS_ACCESS_KEY_ID, 
                                aws_secret_access_key=AWS_SECRET_ACCESS_KEY)
                
                filename = transaction.attachment.split(f"{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/")[1]
                s3.delete_object(Bucket=AWS_STORAGE_BUCKET_NAME, Key=filename)
            except Exception as e:
                print(f"Error deleting attachment from S3: {e}")

        transaction.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# Additional endpoint for transaction statistics
@api_view(['GET'])
def transaction_stats(request, farm_id):
    try:
        farm = Farm.objects.get(pk=farm_id)
    except Farm.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    # Get date filters
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    
    transactions = Transaction.objects.filter(farm=farm)
    
    if start_date:
        transactions = transactions.filter(date__gte=start_date)
    if end_date:
        transactions = transactions.filter(date__lte=end_date)

    # Calculate statistics
    total_income = sum(t.amount for t in transactions.filter(type='income'))
    total_expense = sum(t.amount for t in transactions.filter(type='expense'))
    net_profit = total_income - total_expense
    
    transaction_count = transactions.count()
    income_count = transactions.filter(type='income').count()
    expense_count = transactions.filter(type='expense').count()

    stats = {
        'total_income': float(total_income),
        'total_expense': float(total_expense),
        'net_profit': float(net_profit),
        'total_transactions': transaction_count,
        'income_transactions': income_count,
        'expense_transactions': expense_count,
    }

    return Response(stats)
