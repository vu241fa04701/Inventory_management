from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import F
from products.models import Product
from .models import InventoryTransaction
from .forms import StockUpdateForm


@login_required
def inventory_list(request):
    products = Product.objects.select_related('category').filter(is_active=True).order_by('name')
    low_stock = products.filter(quantity__lte=F('reorder_level'))
    out_of_stock = products.filter(quantity=0)
    context = {
        'products': products,
        'low_stock': low_stock,
        'out_of_stock': out_of_stock,
    }
    return render(request, 'inventory/inventory_list.html', context)


@login_required
def update_stock(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = StockUpdateForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data['action']
            qty = form.cleaned_data['quantity']
            notes = form.cleaned_data['notes']
            prev_qty = product.quantity

            if action == 'add':
                product.quantity += qty
                t_type = 'add'
            elif action == 'reduce':
                if qty > product.quantity:
                    messages.error(request, 'Cannot reduce below 0.')
                    return render(request, 'inventory/update_stock.html', {'form': form, 'product': product})
                product.quantity -= qty
                t_type = 'reduce'
            else:  # adjust
                product.quantity = qty
                t_type = 'adjust'

            product.save()
            InventoryTransaction.objects.create(
                product=product,
                transaction_type=t_type,
                quantity=qty if action != 'adjust' else (qty - prev_qty),
                previous_quantity=prev_qty,
                new_quantity=product.quantity,
                notes=notes,
                performed_by=request.user,
            )
            messages.success(request, f'Stock updated for {product.name}.')
            return redirect('inventory:list')
    else:
        form = StockUpdateForm()
    return render(request, 'inventory/update_stock.html', {'form': form, 'product': product})


@login_required
def inventory_history(request):
    transactions = InventoryTransaction.objects.select_related('product', 'performed_by').order_by('-created_at')[:100]
    return render(request, 'inventory/history.html', {'transactions': transactions})
