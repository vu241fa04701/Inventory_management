from django.contrib import admin
from .models import Sale

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ['id', 'product', 'quantity', 'unit_price', 'total_amount', 'staff_user', 'date']
    list_filter = ['date', 'staff_user']
    readonly_fields = ['total_amount', 'created_at']
