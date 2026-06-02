from rest_framework import generics, status, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.db.models import Sum, Count, F
from django.utils import timezone
from datetime import timedelta

from accounts.models import CustomUser
from products.models import Product, Category
from inventory.models import InventoryTransaction
from sales.models import Sale
from .serializers import (
    UserSerializer, RegisterSerializer, ProductSerializer,
    InventoryTransactionSerializer, StockUpdateSerializer,
    SaleSerializer, SaleCreateSerializer, CategorySerializer
)
from .permissions import IsAdmin, IsStaffOrAdmin


# ─── Auth APIs ────────────────────────────────────────────────────────────────

class RegisterAPIView(generics.CreateAPIView):
    """POST /api/auth/register/"""
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'message': 'User registered successfully.',
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)


class LoginAPIView(APIView):
    """POST /api/auth/login/"""
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(username=username, password=password)
        if user:
            refresh = RefreshToken.for_user(user)
            return Response({
                'message': 'Login successful.',
                'user': UserSerializer(user).data,
                'tokens': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                }
            })
        return Response({'error': 'Invalid credentials.'}, status=status.HTTP_401_UNAUTHORIZED)


class LogoutAPIView(APIView):
    """POST /api/auth/logout/"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            pass
        return Response({'message': 'Logged out successfully.'})


# ─── Product APIs ─────────────────────────────────────────────────────────────

class ProductViewSet(viewsets.ModelViewSet):
    """CRUD /api/products/"""
    queryset = Product.objects.filter(is_active=True).select_related('category', 'supplier')
    serializer_class = ProductSerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdmin()]
        return [IsStaffOrAdmin()]

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()


# ─── Inventory APIs ───────────────────────────────────────────────────────────

class InventoryHistoryAPIView(generics.ListAPIView):
    """GET /api/inventory/history/"""
    serializer_class = InventoryTransactionSerializer
    permission_classes = [IsStaffOrAdmin]

    def get_queryset(self):
        return InventoryTransaction.objects.select_related('product', 'performed_by').order_by('-created_at')[:100]


class StockUpdateAPIView(APIView):
    """POST /api/inventory/<pk>/update/"""
    permission_classes = [IsStaffOrAdmin]

    def post(self, request, pk):
        try:
            product = Product.objects.get(pk=pk, is_active=True)
        except Product.DoesNotExist:
            return Response({'error': 'Product not found.'}, status=404)

        serializer = StockUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        action = data['action']
        qty = data['quantity']
        notes = data.get('notes', '')
        prev_qty = product.quantity

        if action == 'add':
            product.quantity += qty
            t_type = 'add'
        elif action == 'reduce':
            if qty > product.quantity:
                return Response({'error': 'Cannot reduce below 0.'}, status=400)
            product.quantity -= qty
            t_type = 'reduce'
        else:
            product.quantity = qty
            t_type = 'adjust'

        product.save()
        tx = InventoryTransaction.objects.create(
            product=product, transaction_type=t_type,
            quantity=qty if action != 'adjust' else (qty - prev_qty),
            previous_quantity=prev_qty, new_quantity=product.quantity,
            notes=notes, performed_by=request.user
        )
        return Response({
            'message': 'Stock updated.',
            'product': ProductSerializer(product).data,
            'transaction': InventoryTransactionSerializer(tx).data,
        })


# ─── Sales APIs ───────────────────────────────────────────────────────────────

class SaleListCreateAPIView(generics.ListCreateAPIView):
    """GET/POST /api/sales/"""
    permission_classes = [IsStaffOrAdmin]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return SaleCreateSerializer
        return SaleSerializer

    def get_queryset(self):
        qs = Sale.objects.select_related('product', 'staff_user').order_by('-date')
        if not self.request.user.is_admin:
            qs = qs.filter(staff_user=self.request.user)
        return qs

    def perform_create(self, serializer):
        product = serializer.validated_data['product']
        quantity = serializer.validated_data['quantity']
        unit_price = product.selling_price
        prev_qty = product.quantity

        sale = serializer.save(
            staff_user=self.request.user,
            unit_price=unit_price,
            total_amount=unit_price * quantity
        )
        product.quantity -= quantity
        product.save()
        InventoryTransaction.objects.create(
            product=product, transaction_type='sale',
            quantity=quantity, previous_quantity=prev_qty,
            new_quantity=product.quantity,
            notes=f'API Sale #{sale.pk}', performed_by=self.request.user
        )


class SalesReportAPIView(APIView):
    """GET /api/sales/report/"""
    permission_classes = [IsAdmin]

    def get(self, request):
        now = timezone.now()
        period = request.GET.get('period', 'monthly')
        if period == 'daily':
            start = now - timedelta(days=1)
        elif period == 'weekly':
            start = now - timedelta(weeks=1)
        else:
            start = now - timedelta(days=30)

        sales = Sale.objects.filter(date__gte=start)
        totals = sales.aggregate(
            total_revenue=Sum('total_amount'),
            total_sales=Count('id'),
            total_quantity=Sum('quantity')
        )
        top_products = (
            sales.values('product__name')
            .annotate(total_sold=Sum('quantity'), revenue=Sum('total_amount'))
            .order_by('-revenue')[:5]
        )
        return Response({
            'period': period,
            'totals': totals,
            'top_products': list(top_products),
        })


# ─── Dashboard APIs ───────────────────────────────────────────────────────────

class AdminDashboardAPIView(APIView):
    """GET /api/dashboard/admin/"""
    permission_classes = [IsAdmin]

    def get(self, request):
        now = timezone.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return Response({
            'total_products': Product.objects.filter(is_active=True).count(),
            'total_inventory_value': float(
                Product.objects.filter(is_active=True).aggregate(
                    v=Sum(F('quantity') * F('cost_price'))
                )['v'] or 0
            ),
            'total_sales': float(Sale.objects.aggregate(t=Sum('total_amount'))['t'] or 0),
            'monthly_revenue': float(
                Sale.objects.filter(date__gte=month_start).aggregate(r=Sum('total_amount'))['r'] or 0
            ),
            'low_stock_count': Product.objects.filter(
                is_active=True, quantity__lte=F('reorder_level')
            ).count(),
            'total_staff': CustomUser.objects.filter(role='staff').count(),
        })


class StaffDashboardAPIView(APIView):
    """GET /api/dashboard/staff/"""
    permission_classes = [IsStaffOrAdmin]

    def get(self, request):
        now = timezone.now()
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        my_sales = Sale.objects.filter(staff_user=request.user, date__gte=today)
        return Response({
            'today_sales_count': my_sales.count(),
            'today_revenue': float(my_sales.aggregate(t=Sum('total_amount'))['t'] or 0),
            'low_stock_count': Product.objects.filter(
                is_active=True, quantity__lte=F('reorder_level')
            ).count(),
            'total_products': Product.objects.filter(is_active=True).count(),
        })
