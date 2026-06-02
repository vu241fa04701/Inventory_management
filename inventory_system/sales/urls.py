from django.urls import path
from . import views

app_name = 'sales'

urlpatterns = [
    path('', views.sale_list, name='list'),
    path('record/', views.record_sale, name='record'),
    path('<int:pk>/', views.sale_detail, name='detail'),
]
