from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import CustomUser
from products.models import Product, Category, Supplier


class ProductModelTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Electronics')
        self.product = Product.objects.create(
            name='Test Product', sku='TP001',
            cost_price=100, selling_price=150,
            quantity=5, reorder_level=10,
            category=self.category
        )

    def test_product_str(self):
        self.assertIn('Test Product', str(self.product))
        self.assertIn('TP001', str(self.product))

    def test_is_low_stock(self):
        self.assertTrue(self.product.is_low_stock)
        self.product.quantity = 20
        self.assertFalse(self.product.is_low_stock)

    def test_profit_margin(self):
        margin = self.product.profit_margin
        self.assertAlmostEqual(margin, 50.0, places=1)

    def test_inventory_value(self):
        self.assertEqual(self.product.inventory_value, 500)  # 5 * 100

    def test_stock_status_out_of_stock(self):
        self.product.quantity = 0
        self.assertEqual(self.product.stock_status, 'out_of_stock')

    def test_stock_status_low(self):
        self.assertEqual(self.product.stock_status, 'low_stock')

    def test_stock_status_in_stock(self):
        self.product.quantity = 100
        self.assertEqual(self.product.stock_status, 'in_stock')


class ProductCRUDTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = CustomUser.objects.create_user(
            username='admin', password='Admin@1234', role='admin'
        )
        self.staff = CustomUser.objects.create_user(
            username='staff', password='Staff@1234', role='staff'
        )
        self.category = Category.objects.create(name='Test Cat')
        self.product = Product.objects.create(
            name='Existing', sku='EX001',
            cost_price=50, selling_price=100,
            quantity=20, reorder_level=5
        )

    def test_product_list_accessible_by_staff(self):
        self.client.force_login(self.staff)
        resp = self.client.get(reverse('products:list'))
        self.assertEqual(resp.status_code, 200)

    def test_product_create_accessible_by_admin_only(self):
        self.client.force_login(self.staff)
        resp = self.client.get(reverse('products:create'))
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_create_product(self):
        self.client.force_login(self.admin)
        resp = self.client.post(reverse('products:create'), {
            'name': 'New Product', 'sku': 'NP001',
            'cost_price': '80', 'selling_price': '120',
            'quantity': '30', 'reorder_level': '5',
            'is_active': True,
        })
        self.assertEqual(Product.objects.filter(sku='NP001').count(), 1)

    def test_admin_can_delete_product(self):
        self.client.force_login(self.admin)
        resp = self.client.post(reverse('products:delete', args=[self.product.pk]))
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_active)
