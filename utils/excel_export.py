"""
Shared utilities for Excel export functionality.
"""
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
import io
from datetime import datetime


def create_excel_response(workbook, filename):
    """
    Create an HttpResponse with Excel file content.

    Args:
        workbook: openpyxl Workbook object
        filename: Name for the downloaded file (without extension)

    Returns:
        HttpResponse with Excel file
    """
    # Save workbook to bytes
    excel_file = io.BytesIO()
    workbook.save(excel_file)
    excel_file.seek(0)

    # Create response
    response = HttpResponse(
        excel_file.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}.xlsx"'
    return response


def style_header_row(worksheet, header_row=1):
    """
    Apply consistent styling to header row.

    Args:
        worksheet: openpyxl worksheet object
        header_row: Row number for headers (default: 1)
    """
    header_fill = PatternFill(start_color="4CAF50", end_color="4CAF50", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")

    for cell in worksheet[header_row]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")


def auto_adjust_column_width(worksheet):
    """
    Auto-adjust column widths based on content.

    Args:
        worksheet: openpyxl worksheet object
    """
    for column in worksheet.columns:
        max_length = 0
        column_letter = column[0].column_letter

        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass

        adjusted_width = min(max_length + 2, 50)  # Cap at 50
        worksheet.column_dimensions[column_letter].width = adjusted_width


def format_date_for_excel(date_value):
    """
    Format date/datetime for Excel export.

    Args:
        date_value: Date or datetime object

    Returns:
        Formatted string or None
    """
    if not date_value:
        return None

    if isinstance(date_value, datetime):
        return date_value.strftime('%Y-%m-%d %H:%M:%S')
    else:
        return date_value.strftime('%Y-%m-%d')


def apply_filters_from_request(queryset, request, date_field='created_at'):
    """
    Apply common filters from request parameters.

    Args:
        queryset: Django queryset
        request: Django request object
        date_field: Name of the date field to filter on

    Returns:
        Filtered queryset
    """
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    if start_date:
        queryset = queryset.filter(**{f'{date_field}__gte': start_date})
    if end_date:
        queryset = queryset.filter(**{f'{date_field}__lte': end_date})

    return queryset
