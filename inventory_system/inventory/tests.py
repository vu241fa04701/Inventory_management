from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import CustomUser
from products.models import Product
from inventory.models import InventoryTransaction


class InventoryTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = CustomUser.objects.create_user(
            username='admin', password='Admin@1234', role='admin'
        )
        self.staff = CustomUser.objects.create_user(
            username='staff', password='Staff@1234', role='staff'
        )
        self.product = Product.objects.create(
            name='Test', sku='T001',
            cost_price=10, selling_price=20,
            quantity=50, reorder_level=10
        )

    def test_add_stock(self):
        self.client.force_login(self.staff)
        resp = self.client.post(reverse('inventory:update_stock', args=[self.product.pk]), {
            'action': 'add', 'quantity': 20, 'notes': 'Restock'
        })
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 70)
        tx = InventoryTransaction.objects.filter(product=self.product, transaction_type='add').first()
        self.assertIsNotNone(tx)
        self.assertEqual(tx.quantity, 20)
        self.assertEqual(tx.previous_quantity, 50)
        self.assertEqual(tx.new_quantity, 70)

    def test_reduce_stock(self):
        self.client.force_login(self.staff)
        self.client.post(reverse('inventory:update_stock', args=[self.product.pk]), {
            'action': 'reduce', 'quantity': 10, 'notes': ''
        })
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 40)

    def test_reduce_stock_beyond_available_fails(self):
        self.client.force_login(self.staff)
        resp = self.client.post(reverse('inventory:update_stock', args=[self.product.pk]), {
            'action': 'reduce', 'quantity': 999, 'notes': ''
        })
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 50)  # unchanged

    def test_adjust_stock(self):
        self.client.force_login(self.staff)
        self.client.post(reverse('inventory:update_stock', args=[self.product.pk]), {
            'action': 'adjust', 'quantity': 100, 'notes': 'Manual count'
        })
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 100)

    def test_transaction_recorded(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('inventory:update_stock', args=[self.product.pk]), {
            'action': 'add', 'quantity': 5, 'notes': 'test'
        })
        self.assertEqual(InventoryTransaction.objects.count(), 1)

    def test_low_stock_alert_shown(self):
        self.product.quantity = 5  # below reorder_level=10
        self.product.save()
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('inventory:list'))
        self.assertContains(resp, 'Low Stock')
