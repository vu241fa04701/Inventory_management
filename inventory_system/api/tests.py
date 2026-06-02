from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import CustomUser
from products.models import Product, Category


class APIAuthTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = CustomUser.objects.create_user(
            username='admin_api', password='Admin@1234', role='admin'
        )
        self.staff = CustomUser.objects.create_user(
            username='staff_api', password='Staff@1234', role='staff'
        )

    def test_register_api(self):
        resp = self.client.post('/api/auth/register/', {
            'username': 'newuser', 'email': 'new@test.com',
            'password': 'NewUser@1234', 'password2': 'NewUser@1234',
            'role': 'staff'
        })
        self.assertEqual(resp.status_code, 201)
        self.assertIn('tokens', resp.data)

    def test_login_api(self):
        resp = self.client.post('/api/auth/login/', {
            'username': 'admin_api', 'password': 'Admin@1234'
        })
        self.assertEqual(resp.status_code, 200)
        self.assertIn('tokens', resp.data)
        self.assertIn('access', resp.data['tokens'])

    def test_login_invalid_credentials(self):
        resp = self.client.post('/api/auth/login/', {
            'username': 'admin_api', 'password': 'wrong'
        })
        self.assertEqual(resp.status_code, 401)

    def _get_token(self, user, password):
        resp = self.client.post('/api/auth/login/', {
            'username': user.username, 'password': password
        })
        return resp.data['tokens']['access']

    def test_product_list_requires_auth(self):
        resp = self.client.get('/api/products/')
        self.assertEqual(resp.status_code, 401)

    def test_admin_can_create_product_via_api(self):
        token = self._get_token(self.admin, 'Admin@1234')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        cat = Category.objects.create(name='API Cat')
        resp = self.client.post('/api/products/', {
            'name': 'API Product', 'sku': 'API001',
            'cost_price': '50', 'selling_price': '80',
            'quantity': 20, 'reorder_level': 5,
        })
        self.assertEqual(resp.status_code, 201)

    def test_staff_cannot_create_product_via_api(self):
        token = self._get_token(self.staff, 'Staff@1234')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.post('/api/products/', {
            'name': 'Staff Product', 'sku': 'ST001',
            'cost_price': '50', 'selling_price': '80',
            'quantity': 10, 'reorder_level': 2,
        })
        self.assertEqual(resp.status_code, 403)

    def test_admin_dashboard_api(self):
        token = self._get_token(self.admin, 'Admin@1234')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get('/api/dashboard/admin/')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('total_products', resp.data)

    def test_staff_cannot_access_admin_dashboard_api(self):
        token = self._get_token(self.staff, 'Staff@1234')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get('/api/dashboard/admin/')
        self.assertEqual(resp.status_code, 403)
