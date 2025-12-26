"""
Management command to set up demo data for the restaurant system.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from core.models import Table, MenuItem
from decimal import Decimal

User = get_user_model()


class Command(BaseCommand):
    help = 'Sets up demo users, tables, and menu items for the restaurant'

    def handle(self, *args, **options):
        self.stdout.write('Setting up demo data...\n')
        
        # Create demo users
        self.create_users()
        
        # Create tables
        self.create_tables()
        
        # Create menu items
        self.create_menu_items()
        
        self.stdout.write(self.style.SUCCESS('\n✅ Demo data setup complete!'))
        self.stdout.write('\nDemo Credentials:')
        self.stdout.write('  Manager: manager / manager123')
        self.stdout.write('  Cashier: cashier / cashier123')
        self.stdout.write('  Waiter:  waiter / waiter123')

    def create_users(self):
        self.stdout.write('Creating demo users...')
        
        users_data = [
            {
                'username': 'manager',
                'password': 'manager123',
                'email': 'manager@restaurant.com',
                'first_name': 'Restaurant',
                'last_name': 'Manager',
                'role': User.Role.MANAGER,
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'username': 'cashier',
                'password': 'cashier123',
                'email': 'cashier@restaurant.com',
                'first_name': 'John',
                'last_name': 'Cashier',
                'role': User.Role.CASHIER,
            },
            {
                'username': 'waiter',
                'password': 'waiter123',
                'email': 'waiter@restaurant.com',
                'first_name': 'Jane',
                'last_name': 'Waiter',
                'role': User.Role.WAITER,
            },
        ]
        
        for data in users_data:
            password = data.pop('password')
            user, created = User.objects.get_or_create(
                username=data['username'],
                defaults=data
            )
            if created:
                user.set_password(password)
                user.save()
                self.stdout.write(f'  Created: {user.username} ({user.get_role_display()})')
            else:
                self.stdout.write(f'  Exists: {user.username}')

    def create_tables(self):
        self.stdout.write('Creating tables...')
        
        tables_data = [
            {'table_number': 1, 'seating_capacity': 2},
            {'table_number': 2, 'seating_capacity': 4},
            {'table_number': 3, 'seating_capacity': 4},
            {'table_number': 4, 'seating_capacity': 6},
            {'table_number': 5, 'seating_capacity': 6},
            {'table_number': 6, 'seating_capacity': 8},
        ]
        
        for data in tables_data:
            table, created = Table.objects.get_or_create(
                table_number=data['table_number'],
                defaults=data
            )
            if created:
                self.stdout.write(f'  Created: Table {table.table_number}')

    def create_menu_items(self):
        self.stdout.write('Creating menu items...')
        
        menu_items = [
            # Starters
            {'name': 'Vegetable Spring Rolls', 'category': 'STARTER', 'price': Decimal('180.00'), 'description': 'Crispy rolls stuffed with mixed vegetables'},
            {'name': 'Paneer Tikka', 'category': 'STARTER', 'price': Decimal('280.00'), 'description': 'Grilled cottage cheese with spices'},
            {'name': 'Chicken Lollipop', 'category': 'STARTER', 'price': Decimal('320.00'), 'description': 'Spicy chicken wings'},
            {'name': 'Garlic Bread', 'category': 'STARTER', 'price': Decimal('120.00'), 'description': 'Toasted bread with garlic butter'},
            # Mains
            {'name': 'Butter Chicken', 'category': 'MAIN', 'price': Decimal('380.00'), 'description': 'Creamy tomato-based chicken curry'},
            {'name': 'Paneer Butter Masala', 'category': 'MAIN', 'price': Decimal('320.00'), 'description': 'Cottage cheese in rich tomato gravy'},
            {'name': 'Dal Makhani', 'category': 'MAIN', 'price': Decimal('260.00'), 'description': 'Creamy black lentils'},
            {'name': 'Biryani', 'category': 'MAIN', 'price': Decimal('350.00'), 'description': 'Fragrant rice with spices'},
            {'name': 'Naan', 'category': 'MAIN', 'price': Decimal('60.00'), 'description': 'Indian bread'},
            # Drinks
            {'name': 'Fresh Lime Soda', 'category': 'DRINKS', 'price': Decimal('80.00'), 'description': 'Refreshing lime drink'},
            {'name': 'Masala Chai', 'category': 'DRINKS', 'price': Decimal('50.00'), 'description': 'Indian spiced tea'},
            {'name': 'Cold Coffee', 'category': 'DRINKS', 'price': Decimal('120.00'), 'description': 'Iced coffee with cream'},
            {'name': 'Mango Lassi', 'category': 'DRINKS', 'price': Decimal('100.00'), 'description': 'Sweet mango yogurt drink'},
            # Desserts
            {'name': 'Gulab Jamun', 'category': 'DESSERT', 'price': Decimal('120.00'), 'description': 'Fried milk dumplings in sugar syrup'},
            {'name': 'Rasmalai', 'category': 'DESSERT', 'price': Decimal('140.00'), 'description': 'Cheese patties in sweetened milk'},
            {'name': 'Ice Cream', 'category': 'DESSERT', 'price': Decimal('100.00'), 'description': 'Assorted flavors'},
        ]
        
        for data in menu_items:
            item, created = MenuItem.objects.get_or_create(
                name=data['name'],
                defaults=data
            )
            if created:
                self.stdout.write(f'  Created: {item.name}')
