"""
DRF ViewSets and Views for REST API.
"""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.db.models import Sum
from django.utils import timezone
from decimal import Decimal

from accounts.models import User
from core.models import Table, MenuItem, Order, OrderItem, Bill
from core.tasks import notify_kitchen_new_order, broadcast_table_status_update
from .serializers import (
    UserSerializer, TableSerializer, MenuItemSerializer,
    OrderSerializer, OrderCreateSerializer, OrderItemSerializer,
    BillSerializer, DashboardStatsSerializer
)


class IsManager(permissions.BasePermission):
    """Permission class for manager-only endpoints."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'MANAGER'


class IsCashierOrManager(permissions.BasePermission):
    """Permission class for cashier/manager endpoints."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['CASHIER', 'MANAGER']


class IsWaiterOrManager(permissions.BasePermission):
    """Permission class for waiter/manager endpoints."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['WAITER', 'MANAGER']


class TableViewSet(viewsets.ModelViewSet):
    """ViewSet for Table CRUD operations."""
    queryset = Table.objects.all()
    serializer_class = TableSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsManager()]
        return [permissions.IsAuthenticated()]
    
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Update table status."""
        table = self.get_object()
        new_status = request.data.get('status')
        
        if new_status in dict(Table.Status.choices):
            table.status = new_status
            table.save()
            broadcast_table_status_update.delay(table.id)
            return Response({'status': table.status})
        
        return Response({'error': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)


class MenuItemViewSet(viewsets.ModelViewSet):
    """ViewSet for MenuItem CRUD operations."""
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsManager()]
        return [permissions.IsAuthenticated()]
    
    def get_queryset(self):
        queryset = MenuItem.objects.all()
        category = self.request.query_params.get('category')
        available = self.request.query_params.get('available')
        
        if category:
            queryset = queryset.filter(category=category)
        if available is not None:
            queryset = queryset.filter(is_available=available.lower() == 'true')
        
        return queryset
    
    @action(detail=True, methods=['post'])
    def toggle_availability(self, request, pk=None):
        """Toggle menu item availability."""
        item = self.get_object()
        item.is_available = not item.is_available
        item.save()
        return Response({'is_available': item.is_available})


class OrderViewSet(viewsets.ModelViewSet):
    """ViewSet for Order operations."""
    queryset = Order.objects.select_related('table', 'created_by').prefetch_related('items__menu_item')
    
    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        return OrderSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'update_status']:
            return [IsWaiterOrManager()]
        return [permissions.IsAuthenticated()]
    
    def get_queryset(self):
        queryset = Order.objects.select_related('table', 'created_by').prefetch_related('items__menu_item')
        
        status_filter = self.request.query_params.get('status')
        table_id = self.request.query_params.get('table')
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if table_id:
            queryset = queryset.filter(table_id=table_id)
        
        return queryset.order_by('-created_at')
    
    def perform_create(self, serializer):
        order = serializer.save(created_by=self.request.user)
        # Notify kitchen
        notify_kitchen_new_order.delay(order.id)
    
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Update order status."""
        order = self.get_object()
        new_status = request.data.get('status')
        
        if new_status in dict(Order.Status.choices):
            order.status = new_status
            order.save()
            return Response({'status': order.status})
        
        return Response({'error': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'], permission_classes=[IsWaiterOrManager])
    def add_item(self, request, pk=None):
        """Add item to order."""
        order = self.get_object()
        menu_item_id = request.data.get('menu_item_id')
        quantity = request.data.get('quantity', 1)
        
        try:
            menu_item = MenuItem.objects.get(id=menu_item_id, is_available=True)
        except MenuItem.DoesNotExist:
            return Response({'error': 'Menu item not found or unavailable'}, status=status.HTTP_404_NOT_FOUND)
        
        order_item, created = OrderItem.objects.get_or_create(
            order=order,
            menu_item=menu_item,
            defaults={'quantity': quantity, 'unit_price': menu_item.price}
        )
        
        if not created:
            order_item.quantity += quantity
            order_item.save()
        
        return Response(OrderItemSerializer(order_item).data)


class BillViewSet(viewsets.ModelViewSet):
    """ViewSet for Bill operations."""
    queryset = Bill.objects.select_related('order__table', 'generated_by').prefetch_related('order__items__menu_item')
    serializer_class = BillSerializer
    
    def get_permissions(self):
        if self.action in ['generate', 'mark_paid']:
            return [IsCashierOrManager()]
        return [permissions.IsAuthenticated()]
    
    @action(detail=False, methods=['post'], url_path='generate/(?P<order_id>[^/.]+)')
    def generate(self, request, order_id=None):
        """Generate bill for an order."""
        try:
            order = Order.objects.get(id=order_id)
        except Order.DoesNotExist:
            return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Check if bill exists
        if hasattr(order, 'bill') and order.bill:
            return Response(BillSerializer(order.bill).data)
        
        # Create and generate bill
        bill = Bill.objects.create(order=order)
        bill.generate(user=request.user)
        
        return Response(BillSerializer(bill).data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def mark_paid(self, request, pk=None):
        """Mark bill as paid."""
        bill = self.get_object()
        
        if bill.status == Bill.Status.PAID:
            return Response({'message': 'Bill already paid'})
        
        bill.mark_paid()
        broadcast_table_status_update.delay(bill.order.table.id)
        
        return Response(BillSerializer(bill).data)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def dashboard_stats(request):
    """Get dashboard statistics."""
    tables = Table.objects.all()
    today = timezone.now().date()
    
    today_revenue = Bill.objects.filter(
        status=Bill.Status.PAID,
        paid_at__date=today
    ).aggregate(total=Sum('total'))['total'] or Decimal('0.00')
    
    stats = {
        'total_tables': tables.count(),
        'available': tables.filter(status=Table.Status.AVAILABLE).count(),
        'occupied': tables.filter(status=Table.Status.OCCUPIED).count(),
        'bill_requested': tables.filter(status=Table.Status.BILL_REQUESTED).count(),
        'active_orders': Order.objects.exclude(status=Order.Status.SERVED).count(),
        'pending_bills': Bill.objects.filter(status=Bill.Status.PENDING_PAYMENT).count(),
        'today_revenue': today_revenue,
    }
    
    return Response(DashboardStatsSerializer(stats).data)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def current_user(request):
    """Get current authenticated user."""
    return Response(UserSerializer(request.user).data)
