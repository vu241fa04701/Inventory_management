from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

router = DefaultRouter()
router.register('products', views.ProductViewSet, basename='product')

app_name = 'api'

urlpatterns = [
    # Auth
    path('auth/register/', views.RegisterAPIView.as_view(), name='register'),
    path('auth/login/', views.LoginAPIView.as_view(), name='login'),
    path('auth/logout/', views.LogoutAPIView.as_view(), name='logout'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Products (CRUD via router)
    path('', include(router.urls)),

    # Inventory
    path('inventory/history/', views.InventoryHistoryAPIView.as_view(), name='inventory_history'),
    path('inventory/<int:pk>/update/', views.StockUpdateAPIView.as_view(), name='stock_update'),

    # Sales
    path('sales/', views.SaleListCreateAPIView.as_view(), name='sales'),
    path('sales/report/', views.SalesReportAPIView.as_view(), name='sales_report'),

    # Dashboard
    path('dashboard/admin/', views.AdminDashboardAPIView.as_view(), name='admin_dashboard'),
    path('dashboard/staff/', views.StaffDashboardAPIView.as_view(), name='staff_dashboard'),
]
