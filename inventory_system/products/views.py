from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Product, Category, Supplier
from .forms import ProductForm, CategoryForm, SupplierForm
from accounts.decorators import admin_required


@login_required
def product_list(request):
    query = request.GET.get('q', '')
    category_id = request.GET.get('category', '')
    status = request.GET.get('status', '')

    products = Product.objects.select_related('category', 'supplier').filter(is_active=True)

    if query:
        products = products.filter(Q(name__icontains=query) | Q(sku__icontains=query))
    if category_id:
        products = products.filter(category_id=category_id)
    if status == 'low':
        from django.db.models import F
        products = products.filter(quantity__lte=F('reorder_level'))
    elif status == 'out':
        products = products.filter(quantity=0)

    categories = Category.objects.all()
    low_stock_count = Product.objects.filter(quantity__lte=models_low_ref()).count()

    context = {
        'products': products,
        'categories': categories,
        'query': query,
        'selected_category': category_id,
        'selected_status': status,
        'low_stock_count': low_stock_count,
    }
    return render(request, 'products/product_list.html', context)


def models_low_ref():
    from django.db.models import F
    return F('reorder_level')


@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    from inventory.models import InventoryTransaction
    transactions = InventoryTransaction.objects.filter(product=product).order_by('-created_at')[:10]
    return render(request, 'products/product_detail.html', {
        'product': product,
        'transactions': transactions,
    })


@login_required
@admin_required
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product created successfully!')
            return redirect('products:list')
    else:
        form = ProductForm()
    return render(request, 'products/product_form.html', {'form': form, 'title': 'Add Product'})


@login_required
@admin_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product updated successfully!')
            return redirect('products:detail', pk=pk)
    else:
        form = ProductForm(instance=product)
    return render(request, 'products/product_form.html', {'form': form, 'title': 'Edit Product', 'product': product})


@login_required
@admin_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.is_active = False
        product.save()
        messages.success(request, 'Product deleted successfully!')
        return redirect('products:list')
    return render(request, 'products/product_confirm_delete.html', {'product': product})


@login_required
@admin_required
def category_list(request):
    categories = Category.objects.all()
    return render(request, 'products/category_list.html', {'categories': categories})


@login_required
@admin_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category created!')
            return redirect('products:categories')
    else:
        form = CategoryForm()
    return render(request, 'products/category_form.html', {'form': form})


@login_required
@admin_required
def supplier_list(request):
    suppliers = Supplier.objects.all()
    return render(request, 'products/supplier_list.html', {'suppliers': suppliers})


@login_required
@admin_required
def supplier_create(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Supplier created!')
            return redirect('products:suppliers')
    else:
        form = SupplierForm()
    return render(request, 'products/supplier_form.html', {'form': form})
