"""
Core views for the restaurant management system.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST, require_http_methods
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.db import transaction
from decimal import Decimal
import json

from accounts.decorators import role_required, manager_required, cashier_required, waiter_required
from .models import Table, MenuItem, Order, OrderItem, Bill
from .tasks import notify_kitchen_new_order, broadcast_table_status_update


# =====================
# Dashboard Views
# =====================

@login_required
def dashboard(request):
    """Main dashboard showing table statuses and quick actions."""
    tables = Table.objects.all()
    
    # Calculate stats
    stats = {
        'total_tables': tables.count(),
        'available': tables.filter(status=Table.Status.AVAILABLE).count(),
        'occupied': tables.filter(status=Table.Status.OCCUPIED).count(),
        'bill_requested': tables.filter(status=Table.Status.BILL_REQUESTED).count(),
        'active_orders': Order.objects.exclude(status=Order.Status.SERVED).count(),
        'pending_bills': Bill.objects.filter(status=Bill.Status.PENDING_PAYMENT).count(),
    }
    
    # Today's revenue
    today = timezone.now().date()
    today_revenue = Bill.objects.filter(
        status=Bill.Status.PAID,
        paid_at__date=today
    ).aggregate(total=Sum('total'))['total'] or Decimal('0.00')
    
    stats['today_revenue'] = today_revenue
    
    context = {
        'tables': tables,
        'stats': stats,
        'user_role': request.user.role,
    }
    return render(request, 'dashboard/index.html', context)


# =====================
# Table Management Views
# =====================

@login_required
def table_list(request):
    """List all tables."""
    tables = Table.objects.all()
    return render(request, 'tables/list.html', {'tables': tables})


@manager_required
def table_create(request):
    """Create a new table (Manager only)."""
    if request.method == 'POST':
        table_number = request.POST.get('table_number')
        seating_capacity = request.POST.get('seating_capacity', 4)
        
        if Table.objects.filter(table_number=table_number).exists():
            messages.error(request, f'Table {table_number} already exists.')
            return redirect('core:table_list')
        
        Table.objects.create(
            table_number=table_number,
            seating_capacity=seating_capacity
        )
        messages.success(request, f'Table {table_number} created successfully.')
        return redirect('core:table_list')
    
    return render(request, 'tables/create.html')


@manager_required
def table_edit(request, pk):
    """Edit a table (Manager only)."""
    table = get_object_or_404(Table, pk=pk)
    
    if request.method == 'POST':
        table.table_number = request.POST.get('table_number', table.table_number)
        table.seating_capacity = request.POST.get('seating_capacity', table.seating_capacity)
        table.status = request.POST.get('status', table.status)
        table.save()
        messages.success(request, f'Table {table.table_number} updated successfully.')
        return redirect('core:table_list')
    
    return render(request, 'tables/edit.html', {'table': table})


@manager_required
@require_POST
def table_delete(request, pk):
    """Delete a table (Manager only)."""
    table = get_object_or_404(Table, pk=pk)
    table_number = table.table_number
    table.delete()
    messages.success(request, f'Table {table_number} deleted successfully.')
    return redirect('core:table_list')


@login_required
@require_POST
def table_update_status(request, pk):
    """Update table status via AJAX."""
    table = get_object_or_404(Table, pk=pk)
    new_status = request.POST.get('status')
    
    if new_status in dict(Table.Status.choices):
        table.status = new_status
        table.save()
        # Broadcast update via WebSocket (non-blocking)
        try:
            broadcast_table_status_update.delay(table.id)
        except Exception:
            pass
        return JsonResponse({'success': True, 'status': table.status})
    
    return JsonResponse({'success': False, 'error': 'Invalid status'}, status=400)


# =====================
# Menu Management Views
# =====================

@login_required
def menu_list(request):
    """List all menu items."""
    category = request.GET.get('category', '')
    items = MenuItem.objects.all()
    
    if category:
        items = items.filter(category=category)
    
    context = {
        'items': items,
        'categories': MenuItem.Category.choices,
        'selected_category': category,
    }
    return render(request, 'menu/list.html', context)


@manager_required
def menu_create(request):
    """Create a new menu item (Manager only)."""
    if request.method == 'POST':
        MenuItem.objects.create(
            name=request.POST.get('name'),
            category=request.POST.get('category'),
            price=Decimal(request.POST.get('price', '0')),
            description=request.POST.get('description', ''),
            is_available=request.POST.get('is_available') == 'on'
        )
        messages.success(request, 'Menu item created successfully.')
        return redirect('core:menu_list')
    
    return render(request, 'menu/create.html', {'categories': MenuItem.Category.choices})


@manager_required
def menu_edit(request, pk):
    """Edit a menu item (Manager only)."""
    item = get_object_or_404(MenuItem, pk=pk)
    
    if request.method == 'POST':
        item.name = request.POST.get('name', item.name)
        item.category = request.POST.get('category', item.category)
        item.price = Decimal(request.POST.get('price', item.price))
        item.description = request.POST.get('description', item.description)
        item.is_available = request.POST.get('is_available') == 'on'
        item.save()
        messages.success(request, 'Menu item updated successfully.')
        return redirect('core:menu_list')
    
    return render(request, 'menu/edit.html', {'item': item, 'categories': MenuItem.Category.choices})


@manager_required
@require_POST
def menu_delete(request, pk):
    """Delete a menu item (Manager only)."""
    item = get_object_or_404(MenuItem, pk=pk)
    item.delete()
    messages.success(request, 'Menu item deleted successfully.')
    return redirect('core:menu_list')


@manager_required
@require_POST
def menu_toggle_availability(request, pk):
    """Toggle menu item availability via AJAX."""
    item = get_object_or_404(MenuItem, pk=pk)
    item.is_available = not item.is_available
    item.save()
    return JsonResponse({'success': True, 'is_available': item.is_available})


# =====================
# Order Management Views
# =====================

@login_required
def order_list(request):
    """List orders with filters."""
    status = request.GET.get('status', '')
    table_id = request.GET.get('table', '')
    
    orders = Order.objects.select_related('table', 'created_by').prefetch_related('items__menu_item')
    
    if status:
        orders = orders.filter(status=status)
    if table_id:
        orders = orders.filter(table_id=table_id)
    
    context = {
        'orders': orders,
        'statuses': Order.Status.choices,
        'tables': Table.objects.all(),
        'selected_status': status,
        'selected_table': table_id,
    }
    return render(request, 'orders/list.html', context)


@waiter_required
def order_create(request):
    """Create a new order (Waiter/Manager only)."""
    if request.method == 'POST':
        table_id = request.POST.get('table')
        notes = request.POST.get('notes', '')
        items_data = request.POST.get('items', '[]')
        
        try:
            items = json.loads(items_data)
        except json.JSONDecodeError:
            messages.error(request, 'Invalid items data.')
            return redirect('core:order_create')
        
        if not items:
            messages.error(request, 'Please add at least one item to the order.')
            return redirect('core:order_create')
        
        table = get_object_or_404(Table, pk=table_id)
        
        with transaction.atomic():
            order = Order.objects.create(
                table=table,
                created_by=request.user,
                notes=notes
            )
            
            for item_data in items:
                menu_item = get_object_or_404(MenuItem, pk=item_data['id'])
                OrderItem.objects.create(
                    order=order,
                    menu_item=menu_item,
                    quantity=item_data['quantity'],
                    unit_price=menu_item.price
                )
        
        # Notify kitchen (non-blocking - fails gracefully if Celery/Redis not running)
        try:
            notify_kitchen_new_order.delay(order.id)
        except Exception:
            pass  # Kitchen notification is optional
        
        messages.success(request, f'Order #{order.id} created for Table {table.table_number}.')
        return redirect('core:order_list')
    
    context = {
        'tables': Table.objects.filter(status__in=[Table.Status.AVAILABLE, Table.Status.OCCUPIED]),
        'menu_items': MenuItem.objects.filter(is_available=True),
        'categories': MenuItem.Category.choices,
    }
    return render(request, 'orders/create.html', context)


@login_required
def order_detail(request, pk):
    """View order details."""
    order = get_object_or_404(
        Order.objects.select_related('table', 'created_by').prefetch_related('items__menu_item'),
        pk=pk
    )
    return render(request, 'orders/detail.html', {'order': order})


@waiter_required
def order_edit(request, pk):
    """Edit an order (add/remove items, change quantities)."""
    order = get_object_or_404(Order, pk=pk)
    
    if order.status == Order.Status.SERVED:
        messages.error(request, 'Cannot edit a served order.')
        return redirect('core:order_detail', pk=pk)
    
    if request.method == 'POST':
        items_data = request.POST.get('items', '[]')
        notes = request.POST.get('notes', '')
        
        try:
            items = json.loads(items_data)
        except json.JSONDecodeError:
            messages.error(request, 'Invalid items data.')
            return redirect('core:order_edit', pk=pk)
        
        with transaction.atomic():
            # Clear existing items and add new ones
            order.items.all().delete()
            order.notes = notes
            order.save()
            
            for item_data in items:
                menu_item = get_object_or_404(MenuItem, pk=item_data['id'])
                OrderItem.objects.create(
                    order=order,
                    menu_item=menu_item,
                    quantity=item_data['quantity'],
                    unit_price=menu_item.price
                )
        
        messages.success(request, f'Order #{order.id} updated successfully.')
        return redirect('core:order_detail', pk=pk)
    
    context = {
        'order': order,
        'menu_items': MenuItem.objects.filter(is_available=True),
        'categories': MenuItem.Category.choices,
    }
    return render(request, 'orders/edit.html', context)


@login_required
@require_POST
def order_update_status(request, pk):
    """Update order status (any authenticated staff)."""
    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get('status')
    
    if new_status in dict(Order.Status.choices):
        order.status = new_status
        order.save()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'status': order.status})
        
        messages.success(request, f'Order #{order.id} status updated to {order.get_status_display()}.')
        
        # Redirect back to referring page or kitchen
        referer = request.META.get('HTTP_REFERER', '')
        if 'kitchen' in referer:
            return redirect('core:kitchen_display')
        return redirect('core:order_detail', pk=pk)
    
    messages.error(request, 'Invalid status.')
    return redirect('core:order_detail', pk=pk)


# =====================
# Billing Views
# =====================

@login_required
def bill_list(request):
    """List all bills."""
    status = request.GET.get('status', '')
    bills = Bill.objects.select_related('order__table', 'generated_by')
    
    if status:
        bills = bills.filter(status=status)
    
    context = {
        'bills': bills,
        'statuses': Bill.Status.choices,
        'selected_status': status,
    }
    return render(request, 'billing/list.html', context)


@cashier_required
def bill_generate(request, order_id):
    """Generate a bill for an order (Cashier/Manager only)."""
    order = get_object_or_404(Order, pk=order_id)
    
    # Check if bill already exists
    if hasattr(order, 'bill') and order.bill:
        messages.info(request, f'Bill already exists for Order #{order.id}.')
        return redirect('core:bill_detail', pk=order.bill.pk)
    
    # Create and generate bill
    bill = Bill.objects.create(order=order)
    bill.generate(user=request.user)
    
    messages.success(request, f'Bill #{bill.id} generated successfully.')
    return redirect('core:bill_detail', pk=bill.pk)


@login_required
def bill_detail(request, pk):
    """View bill details."""
    bill = get_object_or_404(
        Bill.objects.select_related('order__table', 'generated_by').prefetch_related('order__items__menu_item'),
        pk=pk
    )
    return render(request, 'billing/detail.html', {'bill': bill})


@cashier_required
@require_POST
def bill_mark_paid(request, pk):
    """Mark a bill as paid (Cashier/Manager only)."""
    bill = get_object_or_404(Bill, pk=pk)
    
    if bill.status == Bill.Status.PAID:
        messages.info(request, 'Bill is already marked as paid.')
    else:
        bill.mark_paid()
        # Broadcast table status update (non-blocking)
        try:
            broadcast_table_status_update.delay(bill.order.table.id)
        except Exception:
            pass
        messages.success(request, f'Bill #{bill.id} marked as paid. Table is now available.')
    
    return redirect('core:bill_list')


@login_required
def bill_generate_pdf(request, pk):
    """Generate PDF for a bill."""
    from .utils import generate_bill_pdf
    
    bill = get_object_or_404(
        Bill.objects.select_related('order__table').prefetch_related('order__items__menu_item'),
        pk=pk
    )
    
    pdf_content = generate_bill_pdf(bill)
    
    response = HttpResponse(pdf_content, content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="bill_{bill.id}.pdf"'
    return response


# =====================
# Reports Views (Manager Only)
# =====================

@manager_required
def reports_dashboard(request):
    """Reports dashboard for managers."""
    today = timezone.now().date()
    
    # Today's stats
    today_orders = Order.objects.filter(created_at__date=today)
    today_bills = Bill.objects.filter(paid_at__date=today, status=Bill.Status.PAID)
    
    # Calculate revenues
    today_revenue = today_bills.aggregate(total=Sum('total'))['total'] or Decimal('0.00')
    today_orders_count = today_orders.count()
    today_items_sold = OrderItem.objects.filter(order__created_at__date=today).aggregate(
        total=Sum('quantity')
    )['total'] or 0
    
    # Category breakdown
    category_stats = OrderItem.objects.filter(
        order__created_at__date=today
    ).values('menu_item__category').annotate(
        count=Sum('quantity'),
        revenue=Sum('unit_price')
    )
    
    # Popular items
    popular_items = OrderItem.objects.filter(
        order__created_at__date=today
    ).values('menu_item__name').annotate(
        count=Sum('quantity')
    ).order_by('-count')[:10]
    
    context = {
        'today_revenue': today_revenue,
        'today_orders_count': today_orders_count,
        'today_items_sold': today_items_sold,
        'category_stats': category_stats,
        'popular_items': popular_items,
    }
    return render(request, 'reports/dashboard.html', context)


# =====================
# Kitchen Display View
# =====================

@login_required
def kitchen_display(request):
    """Kitchen display showing active orders."""
    active_orders = Order.objects.filter(
        status__in=[Order.Status.PLACED, Order.Status.IN_KITCHEN]
    ).select_related('table').prefetch_related('items__menu_item').order_by('created_at')
    
    return render(request, 'kitchen/display.html', {'orders': active_orders})
