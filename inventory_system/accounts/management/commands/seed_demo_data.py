"""
Management command to seed the database with demo data.
Run: python manage.py seed_demo_data
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
import random

from accounts.models import CustomUser
from products.models import Product, Category, Supplier
from inventory.models import InventoryTransaction
from sales.models import Sale


class Command(BaseCommand):
    help = 'Seeds the database with demo data for testing'

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING('🌱 Seeding demo data...'))

        # ── Create admin user ──────────────────────────────────────────────
        admin, created = CustomUser.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@smartstock.com',
                'first_name': 'Admin',
                'last_name': 'User',
                'role': 'admin',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            admin.set_password('admin123')
            admin.save()
            self.stdout.write(self.style.SUCCESS('  ✅ Admin user created: admin / admin123'))
        else:
            self.stdout.write('  ℹ️  Admin user already exists')

        # ── Create staff users ─────────────────────────────────────────────
        staff_data = [
            ('john_staff', 'John', 'Smith', 'john@smartstock.com'),
            ('mary_staff', 'Mary', 'Johnson', 'mary@smartstock.com'),
        ]
        for username, first, last, email in staff_data:
            user, created = CustomUser.objects.get_or_create(
                username=username,
                defaults={'email': email, 'first_name': first, 'last_name': last, 'role': 'staff'}
            )
            if created:
                user.set_password('staff123')
                user.save()
                self.stdout.write(self.style.SUCCESS(f'  ✅ Staff user: {username} / staff123'))

        # ── Categories ────────────────────────────────────────────────────
        categories_data = [
            ('Electronics', 'Electronic devices and accessories'),
            ('Clothing', 'Apparel and fashion items'),
            ('Food & Beverages', 'Consumable food items'),
            ('Stationery', 'Office and school supplies'),
            ('Home & Garden', 'Household and garden products'),
            ('Sports', 'Sports equipment and accessories'),
        ]
        categories = {}
        for name, desc in categories_data:
            cat, _ = Category.objects.get_or_create(name=name, defaults={'description': desc})
            categories[name] = cat
        self.stdout.write(self.style.SUCCESS(f'  ✅ {len(categories_data)} categories created'))

        # ── Suppliers ─────────────────────────────────────────────────────
        suppliers_data = [
            ('TechWorld Pvt Ltd', 'contact@techworld.com', '9876543210'),
            ('FashionHub', 'orders@fashionhub.com', '9123456789'),
            ('FoodMart Distributors', 'supply@foodmart.com', '9988776655'),
            ('Office Plus', 'sales@officeplus.com', '9090909090'),
        ]
        suppliers = {}
        for name, email, phone in suppliers_data:
            sup, _ = Supplier.objects.get_or_create(
                name=name, defaults={'email': email, 'phone': phone}
            )
            suppliers[name] = sup
        self.stdout.write(self.style.SUCCESS(f'  ✅ {len(suppliers_data)} suppliers created'))

        # ── Products ──────────────────────────────────────────────────────
        products_data = [
            ('Samsung Galaxy A54', 'EL-001', 'Electronics', 'TechWorld Pvt Ltd', 18000, 22999, 45, 5),
            ('iPhone 13 Case', 'EL-002', 'Electronics', 'TechWorld Pvt Ltd', 200, 499, 120, 15),
            ('USB-C Charging Cable', 'EL-003', 'Electronics', 'TechWorld Pvt Ltd', 80, 199, 200, 30),
            ('Bluetooth Earphones', 'EL-004', 'Electronics', 'TechWorld Pvt Ltd', 500, 1299, 60, 10),
            ('Men\'s Polo T-Shirt', 'CL-001', 'Clothing', 'FashionHub', 150, 399, 80, 20),
            ('Women\'s Kurti', 'CL-002', 'Clothing', 'FashionHub', 200, 549, 60, 15),
            ('Denim Jeans', 'CL-003', 'Clothing', 'FashionHub', 400, 999, 40, 10),
            ('Basmati Rice 5kg', 'FB-001', 'Food & Beverages', 'FoodMart Distributors', 280, 390, 8, 20),
            ('Tata Tea Premium 500g', 'FB-002', 'Food & Beverages', 'FoodMart Distributors', 120, 165, 50, 25),
            ('Maggi Noodles 12-pack', 'FB-003', 'Food & Beverages', 'FoodMart Distributors', 140, 180, 100, 30),
            ('A4 Notebook 200 pages', 'ST-001', 'Stationery', 'Office Plus', 40, 80, 150, 40),
            ('Ball Pen Blue (10 pack)', 'ST-002', 'Stationery', 'Office Plus', 30, 60, 200, 50),
            ('Sticky Notes (5 colors)', 'ST-003', 'Stationery', 'Office Plus', 25, 55, 90, 25),
            ('Yoga Mat', 'SP-001', 'Sports', 'TechWorld Pvt Ltd', 350, 799, 25, 5),
            ('Water Bottle 1L', 'SP-002', 'Sports', 'TechWorld Pvt Ltd', 120, 299, 3, 10),
        ]

        products = []
        for name, sku, cat_name, sup_name, cost, sell, qty, reorder in products_data:
            p, created = Product.objects.get_or_create(
                sku=sku,
                defaults={
                    'name': name,
                    'category': categories.get(cat_name),
                    'supplier': suppliers.get(sup_name),
                    'cost_price': cost,
                    'selling_price': sell,
                    'quantity': qty,
                    'reorder_level': reorder,
                    'description': f'Quality {name} available in stock.',
                }
            )
            products.append(p)

        self.stdout.write(self.style.SUCCESS(f'  ✅ {len(products_data)} products created'))

        # ── Sales (last 6 months) ──────────────────────────────────────────
        staff_users = list(CustomUser.objects.filter(role='staff'))
        if staff_users and products and not Sale.objects.exists():
            now = timezone.now()
            sales_created = 0
            for days_ago in range(180, 0, -1):
                if random.random() < 0.7:  # 70% chance of sales each day
                    num_sales = random.randint(1, 5)
                    for _ in range(num_sales):
                        product = random.choice(products)
                        if product.quantity > 0:
                            qty = random.randint(1, min(5, product.quantity))
                            sale_date = now - timedelta(days=days_ago, hours=random.randint(0, 8))
                            sale = Sale.objects.create(
                                product=product,
                                quantity=qty,
                                unit_price=product.selling_price,
                                total_amount=qty * product.selling_price,
                                date=sale_date,
                                staff_user=random.choice(staff_users),
                            )
                            product.quantity = max(0, product.quantity - qty)
                            product.save(update_fields=['quantity'])
                            sales_created += 1
            self.stdout.write(self.style.SUCCESS(f'  ✅ {sales_created} sales records created'))

        self.stdout.write(self.style.SUCCESS('\n🎉 Demo data seeded successfully!'))
        self.stdout.write(self.style.WARNING('   Login credentials:'))
        self.stdout.write('   Admin  → username: admin    | password: admin123')
        self.stdout.write('   Staff  → username: john_staff | password: staff123')
