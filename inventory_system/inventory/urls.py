from django.urls import path
from . import views

app_name = 'inventory'

urlpatterns = [
    path('', views.inventory_list, name='list'),
    path('<int:pk>/update/', views.update_stock, name='update_stock'),
    path('history/', views.inventory_history, name='history'),
]
