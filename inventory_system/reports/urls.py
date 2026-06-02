from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.report_home, name='home'),
    path('sales/', views.sales_report, name='sales'),
    path('low-stock/', views.low_stock_report, name='low_stock'),
    path('inventory-valuation/', views.inventory_valuation_report, name='inventory_valuation'),
    path('products/', views.product_report, name='products'),
    path('export/sales/excel/', views.export_sales_excel, name='export_sales_excel'),
    path('export/inventory/excel/', views.export_inventory_excel, name='export_inventory_excel'),
    path('export/sales/pdf/', views.export_sales_pdf, name='export_sales_pdf'),
]
