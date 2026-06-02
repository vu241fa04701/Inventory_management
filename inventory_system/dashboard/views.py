from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, F, Q
from django.db.models.functions import TruncMonth, TruncDay
from django.utils import timezone
from datetime import timedelta
import json
from decimal import Decimal

from products.models import Product, Category
from inventory.models import InventoryTransaction
from sales.models import Sale
from accounts.models import CustomUser


def decimal_to_float(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError


@login_required
def dashboard_redirect(request):
    if request.user.is_admin:
        return redirect('dashboard:admin_dashboard')
    return redirect('dashboard:staff_dashboard')


@login_required
def admin_dashboard(request):
    if not request.user.is_admin:
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    now = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Summary stats
    total_products = Product.objects.filter(is_active=True).count()
    total_inventory_value = Product.objects.filter(is_active=True).aggregate(
        val=Sum(F('quantity') * F('cost_price'))
    )['val'] or 0
    total_sales = Sale.objects.aggregate(total=Sum('total_amount'))['total'] or 0
    monthly_revenue = Sale.objects.filter(date__gte=month_start).aggregate(
        rev=Sum('total_amount')
    )['rev'] or 0
    today_revenue = Sale.objects.filter(date__gte=today_start).aggregate(
        rev=Sum('total_amount')
    )['rev'] or 0

    low_stock_products = Product.objects.filter(
        is_active=True, quantity__lte=F('reorder_level')
    ).select_related('category')

    recent_sales = Sale.objects.select_related('product', 'staff_user').order_by('-date')[:10]
    recent_transactions = InventoryTransaction.objects.select_related('product', 'performed_by').order_by('-created_at')[:10]

    # Chart data: Monthly revenue last 6 months
    six_months_ago = now - timedelta(days=180)
    monthly_sales = (
        Sale.objects.filter(date__gte=six_months_ago)
        .annotate(month=TruncMonth('date'))
        .values('month')
        .annotate(revenue=Sum('total_amount'), count=Count('id'))
        .order_by('month')
    )
    monthly_labels = [s['month'].strftime('%b %Y') for s in monthly_sales]
    monthly_revenue_data = [float(s['revenue']) for s in monthly_sales]
    monthly_count_data = [s['count'] for s in monthly_sales]

    # Top selling products
    top_products = (
        Sale.objects.values('product__name')
        .annotate(total_qty=Sum('quantity'), total_rev=Sum('total_amount'))
        .order_by('-total_qty')[:8]
    )
    top_product_labels = [p['product__name'] for p in top_products]
    top_product_data = [p['total_qty'] for p in top_products]

    # Category distribution
    category_data = (
        Product.objects.filter(is_active=True)
        .values('category__name')
        .annotate(count=Count('id'), value=Sum(F('quantity') * F('cost_price')))
        .order_by('-count')
    )
    cat_labels = [c['category__name'] or 'Uncategorized' for c in category_data]
    cat_counts = [c['count'] for c in category_data]

    # Stock trend last 30 days
    thirty_days_ago = now - timedelta(days=30)
    daily_sales = (
        Sale.objects.filter(date__gte=thirty_days_ago)
        .annotate(day=TruncDay('date'))
        .values('day')
        .annotate(total=Sum('total_amount'))
        .order_by('day')
    )
    stock_labels = [s['day'].strftime('%d %b') for s in daily_sales]
    stock_data = [float(s['total']) for s in daily_sales]

    total_staff = CustomUser.objects.filter(role='staff').count()

    context = {
        'total_products': total_products,
        'total_inventory_value': total_inventory_value,
        'total_sales': total_sales,
        'monthly_revenue': monthly_revenue,
        'today_revenue': today_revenue,
        'low_stock_products': low_stock_products,
        'low_stock_count': low_stock_products.count(),
        'recent_sales': recent_sales,
        'recent_transactions': recent_transactions,
        'total_staff': total_staff,
        # Chart JSON
        'monthly_labels': json.dumps(monthly_labels),
        'monthly_revenue_data': json.dumps(monthly_revenue_data),
        'monthly_count_data': json.dumps(monthly_count_data),
        'top_product_labels': json.dumps(top_product_labels),
        'top_product_data': json.dumps(top_product_data),
        'cat_labels': json.dumps(cat_labels),
        'cat_counts': json.dumps(cat_counts),
        'stock_labels': json.dumps(stock_labels),
        'stock_data': json.dumps(stock_data),
    }
    return render(request, 'dashboard/admin_dashboard.html', context)


@login_required
def staff_dashboard(request):
    now = timezone.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    low_stock = Product.objects.filter(
        is_active=True, quantity__lte=F('reorder_level')
    ).select_related('category')

    my_sales_today = Sale.objects.filter(
        staff_user=request.user, date__gte=today_start
    ).aggregate(count=Count('id'), total=Sum('total_amount'))

    recent_my_sales = Sale.objects.filter(
        staff_user=request.user
    ).select_related('product').order_by('-date')[:10]

    total_products = Product.objects.filter(is_active=True).count()

    context = {
        'low_stock': low_stock,
        'low_stock_count': low_stock.count(),
        'my_sales_today': my_sales_today,
        'recent_my_sales': recent_my_sales,
        'total_products': total_products,
    }
    return render(request, 'dashboard/staff_dashboard.html', context)
