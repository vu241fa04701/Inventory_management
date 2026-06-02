from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count
from .models import Sale
from .forms import SaleForm
from products.models import Product
from inventory.models import InventoryTransaction


@login_required
def sale_list(request):
    sales = Sale.objects.select_related('product', 'staff_user').order_by('-date')
    # Filter by date range
    date_from = request.GET.get('from')
    date_to = request.GET.get('to')
    if date_from:
        sales = sales.filter(date__date__gte=date_from)
    if date_to:
        sales = sales.filter(date__date__lte=date_to)
    total = sales.aggregate(total=Sum('total_amount'))['total'] or 0
    return render(request, 'sales/sale_list.html', {
        'sales': sales,
        'total': total,
        'date_from': date_from,
        'date_to': date_to,
    })


@login_required
def record_sale(request):
    if request.method == 'POST':
        form = SaleForm(request.POST)
        if form.is_valid():
            sale = form.save(commit=False)
            product = sale.product
            sale.unit_price = product.selling_price
            sale.total_amount = sale.quantity * sale.unit_price
            sale.staff_user = request.user
            sale.save()

            # Update stock
            prev_qty = product.quantity
            product.quantity -= sale.quantity
            product.save()

            # Record inventory transaction
            InventoryTransaction.objects.create(
                product=product,
                transaction_type='sale',
                quantity=sale.quantity,
                previous_quantity=prev_qty,
                new_quantity=product.quantity,
                notes=f'Sale #{sale.pk}',
                performed_by=request.user,
            )

            messages.success(request, f'Sale recorded! Total: ₹{sale.total_amount}')
            return redirect('sales:list')
    else:
        form = SaleForm()

    # Pre-fill price when product selected
    products_data = {
        str(p.pk): str(p.selling_price)
        for p in Product.objects.filter(is_active=True, quantity__gt=0)
    }
    return render(request, 'sales/record_sale.html', {
        'form': form,
        'products_data': products_data,
    })


@login_required
def sale_detail(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    return render(request, 'sales/sale_detail.html', {'sale': sale})
