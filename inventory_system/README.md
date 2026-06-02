# 📦 SmartStock – Smart Inventory Management System

> A production-quality, hackathon-ready Django inventory management system with role-based access control, real-time analytics, REST API, and export capabilities.

---

## 🚀 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.14, Django 5.x |
| Database | MySQL 8.x |
| Frontend | Bootstrap 5, Chart.js, Custom CSS |
| API | Django REST Framework + JWT |
| Export | ReportLab (PDF), OpenPyXL (Excel) |

---

## 🎯 Features

### Admin
- Full Dashboard with 5 Chart.js charts
- Product CRUD (Create, Read, Update, Delete)
- Inventory Management with history
- Staff Account Management
- Revenue, Sales, Low Stock, Inventory Valuation Reports
- Export to PDF & Excel
- Low Stock Notifications

### Staff
- Dedicated Staff Dashboard
- View Products & Inventory
- Record Sales (auto-reduces stock)
- Update Stock Quantities
- View own sales history

---

## ⚙️ Installation & Setup

### 1. Prerequisites
- Python 3.14+
- MySQL 8.x
- PyCharm (recommended) or any IDE

### 2. Clone / Unzip the project

```bash
cd smart_inventory
```

### 3. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. MySQL Database Setup

Open MySQL and create the database:

```sql
CREATE DATABASE smart_inventory_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 6. Configure Database

Edit `inventory_system/settings.py` and update the database credentials:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'smart_inventory_db',
        'USER': 'root',           # ← your MySQL username
        'PASSWORD': 'yourpass',   # ← your MySQL password
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```

### 7. Run Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 8. Create Superuser (optional – seed command does this too)

```bash
python manage.py createsuperuser
```

### 9. Seed Demo Data ⭐

```bash
python manage.py seed_demo_data
```

This creates:
- **Admin user**: `admin` / `admin123`
- **Staff users**: `john_staff` / `staff123`, `mary_staff` / `staff123`
- 6 categories, 4 suppliers, 15 products
- 6 months of realistic sales history

### 10. Run the Server

```bash
python manage.py runserver
```

Visit: **http://127.0.0.1:8000**

---

## 🔐 Default Login Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| Staff | `john_staff` | `staff123` |

---

## 📂 Project Structure

```
inventory_system/
├── accounts/           # Custom user model, auth, staff management
│   ├── models.py       # CustomUser with role field
│   ├── views.py        # Login, logout, profile, staff CRUD
│   ├── forms.py        # Auth and profile forms
│   ├── decorators.py   # @admin_required decorator
│   ├── urls.py
│   ├── admin.py
│   ├── tests.py
│   └── management/
│       └── commands/
│           └── seed_demo_data.py
├── products/           # Product catalog management
│   ├── models.py       # Product, Category, Supplier
│   ├── views.py        # CRUD views
│   ├── forms.py
│   ├── urls.py
│   └── tests.py
├── inventory/          # Stock tracking
│   ├── models.py       # InventoryTransaction
│   ├── views.py        # Update stock, history
│   ├── forms.py
│   ├── urls.py
│   └── tests.py
├── sales/              # Sales recording
│   ├── models.py       # Sale model
│   ├── views.py        # Record/list sales
│   ├── forms.py
│   ├── urls.py
│   └── tests.py
├── reports/            # Report generation & export
│   ├── views.py        # Sales, low stock, inventory valuation
│   └── urls.py
├── dashboard/          # Admin & Staff dashboards
│   ├── views.py        # Chart data, stats
│   └── urls.py
├── api/                # REST API
│   ├── views.py        # JWT-protected API endpoints
│   ├── serializers.py  # DRF serializers
│   ├── permissions.py  # IsAdmin, IsStaffOrAdmin
│   ├── urls.py
│   └── tests.py
├── templates/          # HTML templates
├── static/             # CSS, JS, images
├── inventory_system/   # Django project settings
│   ├── settings.py
│   └── urls.py
├── manage.py
├── requirements.txt
└── SmartStock_Postman_Collection.json
```

---

## 🌐 URL Routes

| URL | Description |
|-----|-------------|
| `/accounts/login/` | Login page |
| `/accounts/logout/` | Logout |
| `/accounts/staff/` | Staff management (admin only) |
| `/dashboard/admin/` | Admin dashboard |
| `/dashboard/staff/` | Staff dashboard |
| `/products/` | Product list |
| `/products/create/` | Add product (admin only) |
| `/inventory/` | Inventory list |
| `/inventory/<id>/update/` | Update stock |
| `/sales/` | Sales list |
| `/sales/record/` | Record a sale |
| `/reports/` | Reports home |
| `/reports/sales/` | Sales report |
| `/reports/low-stock/` | Low stock report |
| `/reports/inventory-valuation/` | Inventory valuation |
| `/reports/export/sales/excel/` | Export sales Excel |
| `/reports/export/sales/pdf/` | Export sales PDF |

---

## 🔌 REST API Endpoints

### Authentication
```
POST /api/auth/register/          Register new user
POST /api/auth/login/             Login → returns JWT tokens
POST /api/auth/token/refresh/     Refresh access token
POST /api/auth/logout/            Logout
```

### Products (JWT required)
```
GET    /api/products/             List all products
POST   /api/products/             Create product (admin only)
GET    /api/products/{id}/        Get single product
PUT    /api/products/{id}/        Update product (admin only)
PATCH  /api/products/{id}/        Partial update (admin only)
DELETE /api/products/{id}/        Delete product (admin only)
```

### Inventory
```
GET  /api/inventory/history/      Transaction history
POST /api/inventory/{id}/update/  Update stock (action: add/reduce/adjust)
```

### Sales
```
GET  /api/sales/          List sales
POST /api/sales/          Create sale
GET  /api/sales/report/   Sales report (admin only, ?period=daily/weekly/monthly)
```

### Dashboard
```
GET /api/dashboard/admin/   Admin dashboard stats (admin only)
GET /api/dashboard/staff/   Staff dashboard stats
```

---

## 🧪 Running Tests

```bash
# Run all tests
python manage.py test

# Run tests for specific app
python manage.py test accounts
python manage.py test products
python manage.py test inventory
python manage.py test sales
python manage.py test api

# With verbosity
python manage.py test --verbosity=2
```

---

## 📮 Postman API Testing

1. Open Postman
2. Click **Import** → Select `SmartStock_Postman_Collection.json`
3. Set the collection variable `base_url` to `http://localhost:8000/api`
4. Run the **Login** request first – it auto-saves the JWT token
5. All subsequent requests use `{{access_token}}` automatically

---

## 🗃️ Django Admin Panel

Access Django's built-in admin at: **http://127.0.0.1:8000/admin/**

Login with your superuser credentials.

---

## 📊 Dashboard Charts

The admin dashboard includes 4 interactive Chart.js charts:

1. **Monthly Revenue Bar + Line** – 6-month revenue trend with sales count
2. **Category Doughnut** – Inventory distribution by category
3. **Top Products Horizontal Bar** – Top 8 products by units sold
4. **Daily Sales Line** – Last 30 days sales trend

---

## 🔒 Role-Based Access Control

| Feature | Admin | Staff |
|---------|-------|-------|
| Admin Dashboard | ✅ | ❌ |
| Staff Dashboard | ✅ | ✅ |
| View Products | ✅ | ✅ |
| Add/Edit/Delete Products | ✅ | ❌ |
| Update Stock | ✅ | ✅ |
| Record Sales | ✅ | ✅ |
| View All Sales | ✅ | Own only |
| Revenue Reports | ✅ | ❌ |
| Analytics | ✅ | ❌ |
| Staff Management | ✅ | ❌ |
| Export Reports | ✅ | ❌ |

---

## 🎨 UI Features

- Responsive sidebar navigation
- Dark / Light theme toggle (persists via localStorage)
- Product card grid view
- Real-time sale total calculator
- Inline stock progress bars
- Bootstrap 5 alerts with auto-dismiss
- Mobile-friendly responsive design

---

## 📝 Screenshots

> *(After running the project, screenshots can be captured from)*:
> - `/dashboard/admin/` – Admin Dashboard
> - `/products/` – Product Grid
> - `/sales/record/` – Record Sale
> - `/reports/` – Reports Home
> - `/accounts/login/` – Login Page

---

## 👥 Built For

**Hackathon Project** — Smart Inventory Management System  
Stack: Python 3.14 · Django 5 · MySQL · Bootstrap 5 · Chart.js · DRF + JWT

---

## 📄 License

MIT License — Free to use for educational and hackathon purposes.
