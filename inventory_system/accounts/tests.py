from django.test import TestCase, Client
from django.urls import reverse
from django.core.exceptions import PermissionDenied
from accounts.models import CustomUser


class AccountsModelTest(TestCase):
    def setUp(self):
        self.admin = CustomUser.objects.create_user(
            username='admin_test', password='Admin@1234',
            role='admin', email='admin@test.com'
        )
        self.staff = CustomUser.objects.create_user(
            username='staff_test', password='Staff@1234',
            role='staff', email='staff@test.com'
        )

    def test_admin_role_property(self):
        self.assertTrue(self.admin.is_admin)
        self.assertFalse(self.staff.is_admin)

    def test_staff_role_property(self):
        self.assertTrue(self.staff.is_staff_member)
        self.assertFalse(self.admin.is_staff_member)

    def test_str_representation(self):
        self.assertIn('admin_test', str(self.admin))
        self.assertIn('Admin', str(self.admin))


class AuthViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = CustomUser.objects.create_user(
            username='admin_test', password='Admin@1234', role='admin'
        )
        self.staff = CustomUser.objects.create_user(
            username='staff_test', password='Staff@1234', role='staff'
        )

    def test_login_page_loads(self):
        resp = self.client.get(reverse('accounts:login'))
        self.assertEqual(resp.status_code, 200)

    def test_admin_login_redirects_to_admin_dashboard(self):
        resp = self.client.post(reverse('accounts:login'), {
            'username': 'admin_test', 'password': 'Admin@1234'
        })
        self.assertRedirects(resp, reverse('dashboard:admin_dashboard'))

    def test_staff_login_redirects_to_staff_dashboard(self):
        resp = self.client.post(reverse('accounts:login'), {
            'username': 'staff_test', 'password': 'Staff@1234'
        })
        self.assertRedirects(resp, reverse('dashboard:staff_dashboard'))

    def test_invalid_login(self):
        resp = self.client.post(reverse('accounts:login'), {
            'username': 'wrong', 'password': 'wrong'
        })
        self.assertEqual(resp.status_code, 200)

    def test_logout(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('accounts:logout'))
        self.assertRedirects(resp, reverse('accounts:login'))

    def test_staff_cannot_access_staff_management(self):
        self.client.force_login(self.staff)
        resp = self.client.get(reverse('accounts:manage_staff'))
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_access_staff_management(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('accounts:manage_staff'))
        self.assertEqual(resp.status_code, 200)

    def test_unauthenticated_redirects_to_login(self):
        resp = self.client.get(reverse('dashboard:admin_dashboard'))
        self.assertRedirects(resp, '/accounts/login/?next=/dashboard/admin/')
