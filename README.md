# 🍽️ Restaurant POS System

A full-stack Django restaurant point-of-sale system with real-time table management, order workflow, billing, and kitchen display.

![Django](https://img.shields.io/badge/Django-6.0-green)
![DRF](https://img.shields.io/badge/DRF-3.16-blue)
![Channels](https://img.shields.io/badge/Django_Channels-4.0-purple)
![Celery](https://img.shields.io/badge/Celery-5.6-yellowgreen)

## ✨ Features

- **Table Management** - Real-time status tracking (Available, Occupied, Bill Requested)
- **Menu Management** - Categories: Starter, Main, Drinks, Dessert
- **Order System** - Kitchen workflow (Placed → In Kitchen → Served)
- **Billing** - Tax calculation, PDF export, payment tracking
- **Kitchen Display** - Live order queue for kitchen staff
- **Reports** - Daily sales analytics (Manager only)
- **REST API** - Full API with Django REST Framework
- **Real-time Updates** - WebSocket support with Django Channels
- **Background Tasks** - Celery for async operations
- **Docker Ready** - Complete containerization included

## 👥 User Roles

| Role | Permissions |
|------|-------------|
| **Manager** | Full access - tables, menu, orders, bills, reports |
| **Cashier** | Generate bills, mark payments |
| **Waiter** | Create/update orders, update order status |

---

## 🚀 Installation

### Prerequisites
- Python 3.10+
- pip
- (Optional) Docker & Docker Compose
- (Optional) Redis for Celery/WebSockets

### Option 1: Local Development

```bash
# Clone the repository
git clone https://github.com/abhinyaay/restaurant-pos-system.git
cd restaurant-pos-system

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations
python manage.py migrate

# Create demo data (users, tables, menu items)
python manage.py setup_demo

# Start the development server
python manage.py runserver
```

Open http://localhost:8000 in your browser.

### Option 2: Docker

```bash
# Clone the repository
git clone https://github.com/abhinyaay/restaurant-pos-system.git
cd restaurant-pos-system

# Build and run with Docker Compose
docker-compose up --build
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

## � Sample Seed Data

The `python manage.py setup_demo` command creates the following data:

### Users (3)
| Username | Role | Email |
|----------|------|-------|
| manager | Manager | manager@restaurant.com |
| cashier | Cashier | cashier@restaurant.com |
| waiter | Waiter | waiter@restaurant.com |

### Tables (6)
| Table # | Capacity | Status |
|---------|----------|--------|
| 1 | 2 seats | Available |
| 2 | 4 seats | Available |
| 3 | 4 seats | Available |
| 4 | 6 seats | Available |
| 5 | 6 seats | Available |
| 6 | 8 seats | Available |

### Menu Items (16)

**Starters:**
| Item | Price |
|------|-------|
| Vegetable Spring Rolls | ₹180 |
| Paneer Tikka | ₹280 |
| Chicken Lollipop | ₹320 |
| Garlic Bread | ₹120 |

**Main Course:**
| Item | Price |
|------|-------|
| Butter Chicken | ₹380 |
| Paneer Butter Masala | ₹320 |
| Dal Makhani | ₹260 |
| Biryani | ₹350 |
| Naan | ₹60 |

**Drinks:**
| Item | Price |
|------|-------|
| Fresh Lime Soda | ₹80 |
| Masala Chai | ₹50 |
| Cold Coffee | ₹120 |
| Mango Lassi | ₹100 |

**Desserts:**
| Item | Price |
|------|-------|
| Gulab Jamun | ₹120 |
| Rasmalai | ₹140 |
| Ice Cream | ₹100 |

---

## �📖 Usage Guide

### Creating an Order (Waiter)
1. Login as **waiter**
2. Click **"+ New Order"** on dashboard
3. Select a table
4. Click menu items to add to order
5. Click **"Place Order"**

### Kitchen Workflow
1. Go to **Kitchen** page
2. Click **"Start Cooking"** when preparing
3. Click **"Mark Served"** when food is delivered

### Billing (Cashier)
1. After order is served, go to **Orders**
2. Click **"Generate Bill"**
3. Review bill and click **"Mark Paid"**
4. Table automatically becomes available

---

## 📁 Project Structure

```
restaurant-pos-system/
├── accounts/           # User authentication & roles
├── api/                # REST API (DRF ViewSets)
├── core/               # Main app (models, views, templates)
├── restaurant_system/  # Django project settings
├── templates/          # HTML templates
├── static/             # CSS, JavaScript
├── fixtures/           # Sample data
├── Dockerfile          # Docker configuration
├── docker-compose.yml  # Docker Compose setup
└── requirements.txt    # Python dependencies
```

---

## 🔧 Configuration

### Environment Variables

Create a `.env` file (see `.env.example`):

```env
SECRET_KEY=your-secret-key
DEBUG=True
TAX_RATE=10.0
CELERY_BROKER_URL=redis://localhost:6379/0
```

### Running Celery (Optional)

For background tasks and real-time notifications:

```bash
# Start Redis
redis-server

# Start Celery worker
celery -A restaurant_system worker -l INFO

# Start Celery beat (for scheduled tasks)
celery -A restaurant_system beat -l INFO
```

---

## 🛠️ API Endpoints

Base URL: `/api/`

| Endpoint | Methods | Description |
|----------|---------|-------------|
| `/api/tables/` | GET, POST, PUT, DELETE | Table management |
| `/api/menu/` | GET, POST, PUT, DELETE | Menu items |
| `/api/orders/` | GET, POST, PUT | Orders |
| `/api/bills/` | GET | Bills |
| `/api/dashboard/stats/` | GET | Dashboard statistics |

---

## 📝 Tech Stack

- **Backend**: Django 6.0, Django REST Framework
- **Real-time**: Django Channels, WebSockets
- **Background Tasks**: Celery, Redis
- **Database**: SQLite (dev), PostgreSQL (prod)
- **PDF Generation**: WeasyPrint
- **Frontend**: HTML, CSS, JavaScript (vanilla)
- **Containerization**: Docker, Docker Compose

---

## 📄 License

MIT License

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request
