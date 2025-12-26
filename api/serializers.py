"""
DRF Serializers for REST API.
"""

from rest_framework import serializers
from accounts.models import User
from core.models import Table, MenuItem, Order, OrderItem, Bill


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role']
        read_only_fields = ['id']


class TableSerializer(serializers.ModelSerializer):
    """Serializer for Table model."""
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Table
        fields = ['id', 'table_number', 'seating_capacity', 'status', 'status_display', 'updated_at']
        read_only_fields = ['id', 'updated_at']


class MenuItemSerializer(serializers.ModelSerializer):
    """Serializer for MenuItem model."""
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    
    class Meta:
        model = MenuItem
        fields = ['id', 'name', 'category', 'category_display', 'price', 'description', 'is_available']
        read_only_fields = ['id']


class OrderItemSerializer(serializers.ModelSerializer):
    """Serializer for OrderItem model."""
    menu_item_name = serializers.CharField(source='menu_item.name', read_only=True)
    total_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    
    class Meta:
        model = OrderItem
        fields = ['id', 'menu_item', 'menu_item_name', 'quantity', 'unit_price', 'total_price']
        read_only_fields = ['id', 'unit_price', 'total_price']


class OrderSerializer(serializers.ModelSerializer):
    """Serializer for Order model."""
    items = OrderItemSerializer(many=True, read_only=True)
    table_number = serializers.IntegerField(source='table.table_number', read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'id', 'table', 'table_number', 'created_by', 'created_by_username',
            'status', 'status_display', 'notes', 'items', 'subtotal',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']


class OrderCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating orders with items."""
    items = serializers.ListField(
        child=serializers.DictField(),
        write_only=True
    )
    
    class Meta:
        model = Order
        fields = ['table', 'notes', 'items']
    
    def create(self, validated_data):
        items_data = validated_data.pop('items', [])
        order = Order.objects.create(**validated_data)
        
        for item_data in items_data:
            menu_item = MenuItem.objects.get(id=item_data['menu_item_id'])
            OrderItem.objects.create(
                order=order,
                menu_item=menu_item,
                quantity=item_data.get('quantity', 1),
                unit_price=menu_item.price
            )
        
        return order


class BillSerializer(serializers.ModelSerializer):
    """Serializer for Bill model."""
    order_id = serializers.IntegerField(source='order.id', read_only=True)
    table_number = serializers.IntegerField(source='order.table.table_number', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Bill
        fields = [
            'id', 'order_id', 'table_number', 'subtotal', 'tax_rate',
            'tax_amount', 'total', 'status', 'status_display',
            'generated_at', 'paid_at'
        ]
        read_only_fields = ['id', 'subtotal', 'tax_amount', 'total', 'generated_at', 'paid_at']


class DashboardStatsSerializer(serializers.Serializer):
    """Serializer for dashboard statistics."""
    total_tables = serializers.IntegerField()
    available = serializers.IntegerField()
    occupied = serializers.IntegerField()
    bill_requested = serializers.IntegerField()
    active_orders = serializers.IntegerField()
    pending_bills = serializers.IntegerField()
    today_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
