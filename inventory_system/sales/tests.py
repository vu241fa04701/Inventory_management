from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import CustomUser
from products.models import Product
from sales.models import Sale
from inventory.models import InventoryTransaction


class SalesTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = CustomUser.objects.create_user(
            username='admin', password='Admin@1234', role='admin'
        )
        self.staff = CustomUser.objects.create_user(
            username='staff', password='Staff@1234', role='staff'
        )
        self.product = Product.objects.create(
            name='Sale Product', sku='SP001',
            cost_price=50, selling_price=100,
            quantity=30, reorder_level=5
        )

    def test_staff_can_record_sale(self):
        self.client.force_login(self.staff)
        resp = self.client.post(reverse('sales:record'), {
            'product': self.product.pk,
            'quantity': 5,
            'notes': 'Test sale',
        })
        self.assertEqual(Sale.objects.count(), 1)
        sale = Sale.objects.first()
        self.assertEqual(sale.quantity, 5)
        self.assertEqual(float(sale.unit_price), 100.0)
        self.assertEqual(float(sale.total_amount), 500.0)
        self.assertEqual(sale.staff_user, self.staff)

    def test_sale_reduces_stock(self):
        self.client.force_login(self.staff)
        self.client.post(reverse('sales:record'), {
            'product': self.product.pk,
            'quantity': 10,
            'notes': '',
        })
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 20)

    def test_sale_creates_inventory_transaction(self):
        self.client.force_login(self.staff)
        self.client.post(reverse('sales:record'), {
            'product': self.product.pk,
            'quantity': 3,
            'notes': '',
        })
        tx = InventoryTransaction.objects.filter(
            product=self.product, transaction_type='sale'
        ).first()
        self.assertIsNotNone(tx)
        self.assertEqual(tx.quantity, 3)

    def test_cannot_sell_more_than_available(self):
        self.client.force_login(self.staff)
        resp = self.client.post(reverse('sales:record'), {
            'product': self.product.pk,
            'quantity': 9999,
            'notes': '',
        })
        self.assertEqual(Sale.objects.count(), 0)

    def test_sale_list_visible(self):
        self.client.force_login(self.staff)
        resp = self.client.get(reverse('sales:list'))
        self.assertEqual(resp.status_code, 200)


class DashboardAccessTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = CustomUser.objects.create_user(
            username='admin', password='Admin@1234', role='admin'
        )
        self.staff = CustomUser.objects.create_user(
            username='staff', password='Staff@1234', role='staff'
        )

    def test_admin_dashboard_requires_admin(self):
        self.client.force_login(self.staff)
        resp = self.client.get(reverse('dashboard:admin_dashboard'))
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_access_admin_dashboard(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('dashboard:admin_dashboard'))
        self.assertEqual(resp.status_code, 200)

    def test_staff_can_access_staff_dashboard(self):
        self.client.force_login(self.staff)
        resp = self.client.get(reverse('dashboard:staff_dashboard'))
        self.assertEqual(resp.status_code, 200)

    def test_staff_cannot_access_reports(self):
        self.client.force_login(self.staff)
        resp = self.client.get(reverse('reports:home'))
        self.assertEqual(resp.status_code, 403)
