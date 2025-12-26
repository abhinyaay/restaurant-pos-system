from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from decimal import Decimal


class Table(models.Model):
    """Restaurant table with status tracking."""
    
    class Status(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'Available'
        OCCUPIED = 'OCCUPIED', 'Occupied'
        BILL_REQUESTED = 'BILL_REQUESTED', 'Bill Requested'
        CLOSED = 'CLOSED', 'Closed'
    
    table_number = models.PositiveIntegerField(unique=True)
    seating_capacity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        default=4
    )
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.AVAILABLE
    )
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['table_number']
        verbose_name = 'Table'
        verbose_name_plural = 'Tables'
    
    def __str__(self):
        return f"Table {self.table_number} ({self.get_status_display()})"
    
    def mark_occupied(self):
        """Mark table as occupied when order is placed."""
        self.status = self.Status.OCCUPIED
        self.save(update_fields=['status', 'updated_at'])
    
    def mark_bill_requested(self):
        """Mark table as bill requested."""
        self.status = self.Status.BILL_REQUESTED
        self.save(update_fields=['status', 'updated_at'])
    
    def mark_closed(self):
        """Mark table as closed when bill is generated."""
        self.status = self.Status.CLOSED
        self.save(update_fields=['status', 'updated_at'])
    
    def mark_available(self):
        """Mark table as available when bill is paid."""
        self.status = self.Status.AVAILABLE
        self.save(update_fields=['status', 'updated_at'])


class MenuItem(models.Model):
    """Restaurant menu item."""
    
    class Category(models.TextChoices):
        STARTER = 'STARTER', 'Starter'
        MAIN = 'MAIN', 'Main Course'
        DRINKS = 'DRINKS', 'Drinks'
        DESSERT = 'DESSERT', 'Dessert'
    
    name = models.CharField(max_length=100)
    category = models.CharField(
        max_length=10,
        choices=Category.choices,
        default=Category.MAIN
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    description = models.TextField(blank=True, default='')
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['category', 'name']
        verbose_name = 'Menu Item'
        verbose_name_plural = 'Menu Items'
    
    def __str__(self):
        availability = "✓" if self.is_available else "✗"
        return f"{self.name} - ₹{self.price} [{availability}]"


class Order(models.Model):
    """Customer order for a table."""
    
    class Status(models.TextChoices):
        PLACED = 'PLACED', 'Placed'
        IN_KITCHEN = 'IN_KITCHEN', 'In Kitchen'
        SERVED = 'SERVED', 'Served'
    
    table = models.ForeignKey(
        Table,
        on_delete=models.CASCADE,
        related_name='orders'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='orders_created'
    )
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.PLACED
    )
    notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'
    
    def __str__(self):
        return f"Order #{self.id} - Table {self.table.table_number}"
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        # Auto-set table to occupied when new order is placed
        if is_new:
            self.table.mark_occupied()
    
    @property
    def subtotal(self):
        """Calculate order subtotal from all items."""
        return sum(item.total_price for item in self.items.all())
    
    def get_items_count(self):
        """Get total number of items in order."""
        return sum(item.quantity for item in self.items.all())


class OrderItem(models.Model):
    """Individual item in an order."""
    
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )
    menu_item = models.ForeignKey(
        MenuItem,
        on_delete=models.PROTECT,
        related_name='order_items'
    )
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)]
    )
    # Store price at time of order (in case menu prices change)
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    
    class Meta:
        verbose_name = 'Order Item'
        verbose_name_plural = 'Order Items'
    
    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"
    
    def save(self, *args, **kwargs):
        # Capture the price at order time
        if not self.unit_price:
            self.unit_price = self.menu_item.price
        super().save(*args, **kwargs)
    
    @property
    def total_price(self):
        """Calculate total price for this item (quantity * unit_price)."""
        return self.quantity * self.unit_price


class Bill(models.Model):
    """Bill for an order."""
    
    class Status(models.TextChoices):
        NOT_GENERATED = 'NOT_GENERATED', 'Not Generated'
        PENDING_PAYMENT = 'PENDING_PAYMENT', 'Pending Payment'
        PAID = 'PAID', 'Paid'
    
    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='bill'
    )
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )
    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('10.00'),  # 10% default tax
        help_text="Tax rate in percentage"
    )
    tax_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )
    total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.NOT_GENERATED
    )
    generated_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='bills_generated'
    )
    
    class Meta:
        verbose_name = 'Bill'
        verbose_name_plural = 'Bills'
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"Bill #{self.id} - Order #{self.order.id} - ₹{self.total}"
    
    def calculate_totals(self):
        """Calculate subtotal, tax, and total from order items."""
        self.subtotal = self.order.subtotal
        self.tax_amount = (self.subtotal * self.tax_rate) / Decimal('100')
        self.total = self.subtotal + self.tax_amount
        return self
    
    def generate(self, user=None):
        """Generate the bill."""
        from django.utils import timezone
        self.calculate_totals()
        self.status = self.Status.PENDING_PAYMENT
        self.generated_at = timezone.now()
        self.generated_by = user
        self.save()
        # Mark table as bill requested
        self.order.table.mark_bill_requested()
    
    def mark_paid(self):
        """Mark bill as paid and reset table."""
        from django.utils import timezone
        self.status = self.Status.PAID
        self.paid_at = timezone.now()
        self.save()
        # Mark table as closed then available
        self.order.table.mark_available()
