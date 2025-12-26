"""
Celery tasks for restaurant operations.
"""

from celery import shared_task
from django.utils import timezone
from django.conf import settings
from django.core.mail import send_mail
from datetime import timedelta


@shared_task
def notify_kitchen_new_order(order_id):
    """
    Send notification when a new order is placed.
    In production, this could send to a kitchen display system or email.
    """
    from core.models import Order
    
    try:
        order = Order.objects.select_related('table', 'created_by').prefetch_related('items__menu_item').get(id=order_id)
    except Order.DoesNotExist:
        return f"Order {order_id} not found"
    
    items_list = "\n".join([
        f"  - {item.quantity}x {item.menu_item.name}"
        for item in order.items.all()
    ])
    
    message = f"""
    🍽️ NEW ORDER RECEIVED!
    
    Order #{order.id} - Table {order.table.table_number}
    Created by: {order.created_by.username if order.created_by else 'Unknown'}
    Time: {order.created_at.strftime('%H:%M:%S')}
    
    Items:
    {items_list}
    
    Notes: {order.notes or 'None'}
    """
    
    print(message)  # Console output for demo
    
    # In production, send email or push notification
    # send_mail(
    #     subject=f'New Order #{order.id} - Table {order.table.table_number}',
    #     message=message,
    #     from_email='kitchen@restaurant.com',
    #     recipient_list=['kitchen@restaurant.com'],
    # )
    
    return f"Kitchen notified for Order #{order_id}"


@shared_task
def auto_close_abandoned_tables():
    """
    Automatically close tables that have been occupied without activity
    for more than the configured hours (default: 4 hours).
    """
    from core.models import Table
    
    hours = getattr(settings, 'ABANDONED_TABLE_HOURS', 4)
    threshold = timezone.now() - timedelta(hours=hours)
    
    # Find occupied tables not updated in threshold time
    abandoned_tables = Table.objects.filter(
        status__in=[Table.Status.OCCUPIED, Table.Status.BILL_REQUESTED],
        updated_at__lt=threshold
    )
    
    count = 0
    for table in abandoned_tables:
        table.mark_available()
        count += 1
        print(f"Auto-closed abandoned Table {table.table_number}")
    
    return f"Auto-closed {count} abandoned tables"


@shared_task
def alert_pending_bills():
    """
    Alert manager when bills are pending payment for too long (> 30 minutes).
    """
    from core.models import Bill
    from accounts.models import User
    
    threshold = timezone.now() - timedelta(minutes=30)
    
    pending_bills = Bill.objects.filter(
        status=Bill.Status.PENDING_PAYMENT,
        generated_at__lt=threshold
    ).select_related('order__table')
    
    if not pending_bills.exists():
        return "No pending bills to alert"
    
    # Get all managers
    managers = User.objects.filter(role=User.Role.MANAGER)
    
    bills_info = "\n".join([
        f"  - Bill #{bill.id}: Table {bill.order.table.table_number}, "
        f"Amount: ₹{bill.total}, Pending since: {bill.generated_at.strftime('%H:%M')}"
        for bill in pending_bills
    ])
    
    message = f"""
    ⚠️ PENDING BILLS ALERT
    
    The following bills have been pending payment for over 30 minutes:
    
    {bills_info}
    
    Please follow up with the respective tables.
    """
    
    print(message)  # Console output for demo
    
    # In production, send to managers
    # for manager in managers:
    #     send_mail(
    #         subject='Pending Bills Alert',
    #         message=message,
    #         from_email='alerts@restaurant.com',
    #         recipient_list=[manager.email],
    #     )
    
    return f"Alerted managers about {pending_bills.count()} pending bills"


@shared_task  
def broadcast_table_status_update(table_id):
    """
    Broadcast table status update via WebSocket.
    """
    from core.models import Table
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync
    
    try:
        table = Table.objects.get(id=table_id)
    except Table.DoesNotExist:
        return f"Table {table_id} not found"
    
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        'tables',
        {
            'type': 'table_status_update',
            'table_id': table.id,
            'table_number': table.table_number,
            'status': table.status,
            'status_display': table.get_status_display(),
        }
    )
    
    return f"Broadcasted status update for Table {table.table_number}"
