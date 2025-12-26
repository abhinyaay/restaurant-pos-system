# 🍽️ Restaurant Live Table Order & Billing System

A full-stack Django application for managing restaurant dine-in orders, table occupancy, and billing with real-time visibility.

![Django](https://img.shields.io/badge/Django-6.0-green)
![DRF](https://img.shields.io/badge/DRF-3.16-blue)
![Channels](https://img.shields.io/badge/Django_Channels-4.0-purple)
![Celery](https://img.shields.io/badge/Celery-5.6-yellowgreen)

## ✨ Features

### Core Functionality
- **Table Management**: CRUD operations with real-time status tracking (Available, Occupied, Bill Requested, Closed)
- **Menu Management**: Manage items with categories (Starter, Main, Drinks, Dessert) and availability toggle
- **Order System**: Create/edit orders, assign to tables, track status (Placed → In Kitchen → Served)
- **Billing**: Generate bills with tax calculation, mark as paid, auto-reset tables
- **Kitchen Display**: Real-time view of active orders for kitchen staff

### Staff Roles (RBAC)
| Role | Permissions |
|------|-------------|
| **Waiter** | Create/update orders, update order status |
| **Cashier** | Generate bills, mark payments |
| **Manager** | All of the above + CRUD menu/tables + view reports |

### Bonus Features ✅
- ✅ **Real-time Updates**: WebSocket integration with Django Channels
- ✅ **REST API**: Full API with Django REST Framework
- ✅ **PDF Bill Export**: Generate downloadable PDF bills
- ✅ **Daily Reports**: Sales analytics for managers
- ✅ **Docker Setup**: Complete containerization
- ✅ **Background Tasks**: Celery for notifications and auto-cleanup

---

## 🚀 Quick Start

### Option 1: Local Development

```bash
# Clone and navigate
git clone <repository-url>
cd django-assignment

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Setup demo data (creates users, tables, menu items)
python manage.py setup_demo

# Start the server
python manage.py runserver
```

Open http://localhost:8000 in your browser.

### Option 2: Docker

```bash
# Build and run all services
docker-compose up --build

# In another terminal, run migrations and setup
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py setup_demo
```

Open http://localhost:8000 in your browser.

---

## 🔐 Demo Credentials

| Role | Username | Password |
|------|----------|----------|
| Manager | `manager` | `manager123` |
| Cashier | `cashier` | `cashier123` |
| Waiter | `waiter` | `waiter123` |

---

## 📁 Project Structure

```
django-assignment/
├── restaurant_system/      # Project settings & configuration
│   ├── settings.py         # Django settings
│   ├── urls.py              # Root URL configuration
│   ├── asgi.py              # ASGI config for WebSockets
│   └── celery.py            # Celery configuration
├── accounts/                # User authentication & roles
│   ├── models.py            # Custom User model
│   ├── decorators.py        # Role-based decorators
│   └── views.py             # Login/logout views
├── core/                    # Main application
│   ├── models.py            # Table, MenuItem, Order, Bill models
│   ├── views.py             # All view logic
│   ├── urls.py              # URL routing
│   ├── admin.py             # Admin configuration
│   ├── consumers.py         # WebSocket consumers
│   ├── tasks.py             # Celery tasks
│   └── utils.py             # PDF generation
├── api/                     # REST API
│   ├── serializers.py       # DRF serializers
│   ├── views.py             # API viewsets
│   └── urls.py              # API routing
├── templates/               # HTML templates
├── static/                  # CSS, JS files
├── fixtures/                # Sample data
└── docker-compose.yml       # Docker configuration
```

---

## 🔄 Workflow

### Order Lifecycle
```
[Create Order] → Placed → In Kitchen → Served → [Generate Bill] → Paid
```

### Table Status Flow
```
Available → Occupied (when order created)
         → Bill Requested (when bill generated)
         → Available (when payment marked)
```

---

## 🛠️ API Endpoints

Base URL: `/api/`

| Endpoint | Methods | Description |
|----------|---------|-------------|
| `/api/tables/` | GET, POST, PUT, DELETE | Table CRUD |
| `/api/menu/` | GET, POST, PUT, DELETE | Menu items |
| `/api/orders/` | GET, POST, PUT | Order management |
| `/api/bills/` | GET | Bill listing |
| `/api/bills/generate/<order_id>/` | POST | Generate bill |
| `/api/bills/<id>/mark_paid/` | POST | Mark as paid |
| `/api/dashboard/stats/` | GET | Dashboard statistics |

---

## ⚙️ Configuration

### Environment Variables

Copy `.env.example` to `.env` and customize:

```env
SECRET_KEY=your-secret-key
DEBUG=True
TAX_RATE=10.0
ABANDONED_TABLE_HOURS=4
CELERY_BROKER_URL=redis://localhost:6379/0
```

### Celery Tasks

Run Celery worker and beat for background tasks:

```bash
# Worker
celery -A restaurant_system worker -l INFO

# Beat scheduler (for periodic tasks)
celery -A restaurant_system beat -l INFO
```

---

## 🧪 Testing

```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test core
python manage.py test accounts
python manage.py test api
```

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (Templates)                  │
│  Dashboard │ Tables │ Menu │ Orders │ Bills │ Kitchen   │
└─────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌───────────────┐  ┌────────────────┐  ┌──────────────┐
│  Django Views │  │  REST API      │  │  WebSocket   │
│  (Templates)  │  │  (DRF)         │  │  (Channels)  │
└───────────────┘  └────────────────┘  └──────────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            │
                ┌───────────┴───────────┐
                │     Django ORM        │
                │   (Models/Database)   │
                └───────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌───────────────┐  ┌────────────────┐  ┌──────────────┐
│    SQLite     │  │     Redis      │  │    Celery    │
│  (Database)   │  │  (Cache/WS)    │  │   (Tasks)    │
└───────────────┘  └────────────────┘  └──────────────┘
```

---

## 📝 Assumptions

1. Single restaurant (no multi-tenancy)
2. Simple payment flow (mark as paid, no gateway integration)
3. Tax rate is flat percentage (configurable)
4. Prices captured at order time to preserve history
5. One active order per table at a time
6. Email notifications use console backend for demo

---

## 📄 License

MIT License

---

## 🙏 Acknowledgments

- Django & Django REST Framework
- Django Channels for WebSocket support
- Celery for background task processing
- WeasyPrint for PDF generation
