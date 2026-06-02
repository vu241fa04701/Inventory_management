from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.db.models import Sum, Count, F
from django.utils import timezone
from datetime import timedelta, date
from accounts.decorators import admin_required
from sales.models import Sale
from products.models import Product
from inventory.models import InventoryTransaction
import io


@login_required
@admin_required
def report_home(request):
    return render(request, 'reports/report_home.html')


@login_required
@admin_required
def sales_report(request):
    period = request.GET.get('period', 'monthly')
    now = timezone.now()

    if period == 'daily':
        start = now - timedelta(days=1)
        title = 'Daily Sales Report'
    elif period == 'weekly':
        start = now - timedelta(weeks=1)
        title = 'Weekly Sales Report'
    else:
        start = now - timedelta(days=30)
        title = 'Monthly Sales Report'

    sales = Sale.objects.filter(date__gte=start).select_related('product', 'staff_user').order_by('-date')
    totals = sales.aggregate(
        total_revenue=Sum('total_amount'),
        total_quantity=Sum('quantity'),
        total_sales=Count('id')
    )

    context = {
        'sales': sales,
        'totals': totals,
        'period': period,
        'title': title,
        'start': start,
    }
    return render(request, 'reports/sales_report.html', context)


@login_required
@admin_required
def low_stock_report(request):
    products = Product.objects.filter(
        is_active=True, quantity__lte=F('reorder_level')
    ).select_related('category', 'supplier').order_by('quantity')
    return render(request, 'reports/low_stock_report.html', {'products': products})


@login_required
@admin_required
def inventory_valuation_report(request):
    products = Product.objects.filter(is_active=True).select_related('category').order_by('category__name', 'name')
    total_value = products.aggregate(
        val=Sum(F('quantity') * F('cost_price'))
    )['val'] or 0
    total_selling_value = products.aggregate(
        val=Sum(F('quantity') * F('selling_price'))
    )['val'] or 0
    return render(request, 'reports/inventory_valuation.html', {
        'products': products,
        'total_value': total_value,
        'total_selling_value': total_selling_value,
        'potential_profit': total_selling_value - total_value,
    })


@login_required
@admin_required
def export_sales_excel(request):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Sales Report'

    # Header styling
    header_fill = PatternFill(start_color='1e3a5f', end_color='1e3a5f', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)

    headers = ['Sale ID', 'Product', 'Quantity', 'Unit Price (₹)', 'Total Amount (₹)', 'Staff', 'Date']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    sales = Sale.objects.select_related('product', 'staff_user').order_by('-date')
    for row, sale in enumerate(sales, 2):
        ws.cell(row=row, column=1, value=sale.pk)
        ws.cell(row=row, column=2, value=sale.product.name)
        ws.cell(row=row, column=3, value=sale.quantity)
        ws.cell(row=row, column=4, value=float(sale.unit_price))
        ws.cell(row=row, column=5, value=float(sale.total_amount))
        ws.cell(row=row, column=6, value=sale.staff_user.username if sale.staff_user else 'N/A')
        ws.cell(row=row, column=7, value=sale.date.strftime('%Y-%m-%d %H:%M'))

    for col in range(1, 8):
        ws.column_dimensions[get_column_letter(col)].width = 18

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="sales_report.xlsx"'
    wb.save(response)
    return response


@login_required
@admin_required
def export_inventory_excel(request):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Inventory Report'

    header_fill = PatternFill(start_color='1e3a5f', end_color='1e3a5f', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)

    headers = ['Product Name', 'SKU', 'Category', 'Quantity', 'Reorder Level', 'Cost Price (₹)', 'Selling Price (₹)', 'Stock Value (₹)', 'Status']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font

    products = Product.objects.filter(is_active=True).select_related('category')
    for row, p in enumerate(products, 2):
        status = 'Out of Stock' if p.quantity == 0 else ('Low Stock' if p.is_low_stock else 'In Stock')
        ws.cell(row=row, column=1, value=p.name)
        ws.cell(row=row, column=2, value=p.sku)
        ws.cell(row=row, column=3, value=p.category.name if p.category else 'N/A')
        ws.cell(row=row, column=4, value=p.quantity)
        ws.cell(row=row, column=5, value=p.reorder_level)
        ws.cell(row=row, column=6, value=float(p.cost_price))
        ws.cell(row=row, column=7, value=float(p.selling_price))
        ws.cell(row=row, column=8, value=float(p.inventory_value))
        ws.cell(row=row, column=9, value=status)

    for col in range(1, 10):
        ws.column_dimensions[get_column_letter(col)].width = 20

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="inventory_report.xlsx"'
    wb.save(response)
    return response


@login_required
@admin_required
def export_sales_pdf(request):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), rightMargin=1*cm, leftMargin=1*cm, topMargin=2*cm, bottomMargin=1*cm)
    styles = getSampleStyleSheet()
    elements = []

    title_style = ParagraphStyle('Title', parent=styles['Title'], fontSize=18, textColor=colors.HexColor('#1e3a5f'))
    elements.append(Paragraph('Smart Inventory - Sales Report', title_style))
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph(f'Generated: {timezone.now().strftime("%Y-%m-%d %H:%M")}', styles['Normal']))
    elements.append(Spacer(1, 0.5*cm))

    sales = Sale.objects.select_related('product', 'staff_user').order_by('-date')
    data = [['#', 'Product', 'Qty', 'Unit Price', 'Total', 'Staff', 'Date']]
    for sale in sales:
        data.append([
            str(sale.pk),
            sale.product.name[:25],
            str(sale.quantity),
            f'₹{sale.unit_price}',
            f'₹{sale.total_amount}',
            sale.staff_user.username if sale.staff_user else 'N/A',
            sale.date.strftime('%Y-%m-%d'),
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4f8')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="sales_report.pdf"'
    return response


@login_required
@admin_required
def product_report(request):
    products = Product.objects.filter(is_active=True).select_related('category', 'supplier')
    sales_data = Sale.objects.values('product_id').annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum('total_amount')
    )
    sales_map = {s['product_id']: s for s in sales_data}
    for p in products:
        s = sales_map.get(p.pk, {})
        p.total_sold = s.get('total_sold', 0)
        p.total_revenue = s.get('total_revenue', 0)
    return render(request, 'reports/product_report.html', {'products': products})
