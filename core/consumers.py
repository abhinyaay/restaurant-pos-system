"""
WebSocket consumers for real-time updates.
"""

import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from asgiref.sync import sync_to_async


class TableStatusConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time table status updates.
    All connected clients will receive updates when table statuses change.
    """
    
    async def connect(self):
        """Handle new WebSocket connection."""
        self.room_group_name = 'tables'
        
        # Join the tables group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send current table statuses on connect
        tables_data = await self.get_all_tables()
        await self.send(text_data=json.dumps({
            'type': 'initial_state',
            'tables': tables_data
        }))
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnect."""
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
    
    async def receive(self, text_data):
        """Handle incoming message from WebSocket."""
        # Currently no client-to-server messages needed
        pass
    
    async def table_status_update(self, event):
        """
        Handle table status update event from channel layer.
        Broadcast to connected WebSocket clients.
        """
        await self.send(text_data=json.dumps({
            'type': 'table_update',
            'table_id': event['table_id'],
            'table_number': event['table_number'],
            'status': event['status'],
            'status_display': event['status_display'],
        }))
    
    async def order_update(self, event):
        """
        Handle order update event from channel layer.
        """
        await self.send(text_data=json.dumps({
            'type': 'order_update',
            'order_id': event['order_id'],
            'table_number': event['table_number'],
            'status': event['status'],
        }))
    
    @database_sync_to_async
    def get_all_tables(self):
        """Get all tables with their current status."""
        from core.models import Table
        
        tables = Table.objects.all().order_by('table_number')
        return [
            {
                'id': table.id,
                'table_number': table.table_number,
                'seating_capacity': table.seating_capacity,
                'status': table.status,
                'status_display': table.get_status_display(),
            }
            for table in tables
        ]


class KitchenConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for kitchen display.
    Shows active orders and their status.
    """
    
    async def connect(self):
        """Handle new WebSocket connection."""
        self.room_group_name = 'kitchen'
        
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send current active orders
        orders_data = await self.get_active_orders()
        await self.send(text_data=json.dumps({
            'type': 'initial_orders',
            'orders': orders_data
        }))
    
    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
    
    async def new_order(self, event):
        """Handle new order notification."""
        await self.send(text_data=json.dumps({
            'type': 'new_order',
            'order': event['order']
        }))
    
    async def order_status_update(self, event):
        """Handle order status update."""
        await self.send(text_data=json.dumps({
            'type': 'order_status_update',
            'order_id': event['order_id'],
            'status': event['status'],
        }))
    
    @database_sync_to_async
    def get_active_orders(self):
        """Get all active orders (not served yet)."""
        from core.models import Order
        
        orders = Order.objects.filter(
            status__in=[Order.Status.PLACED, Order.Status.IN_KITCHEN]
        ).select_related('table').prefetch_related('items__menu_item').order_by('created_at')
        
        return [
            {
                'id': order.id,
                'table_number': order.table.table_number,
                'status': order.status,
                'status_display': order.get_status_display(),
                'created_at': order.created_at.isoformat(),
                'items': [
                    {
                        'name': item.menu_item.name,
                        'quantity': item.quantity,
                    }
                    for item in order.items.all()
                ]
            }
            for order in orders
        ]
