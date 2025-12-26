from django.contrib import admin
from .models import Table, MenuItem, Order, OrderItem, Bill


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ('table_number', 'seating_capacity', 'status', 'updated_at')
    list_filter = ('status', 'seating_capacity')
    search_fields = ('table_number',)
    ordering = ('table_number',)
    list_editable = ('status',)


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'is_available', 'updated_at')
    list_filter = ('category', 'is_available')
    search_fields = ('name', 'description')
    ordering = ('category', 'name')
    list_editable = ('price', 'is_available')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    readonly_fields = ('unit_price', 'total_price')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'table', 'status', 'created_by', 'created_at', 'get_items_count')
    list_filter = ('status', 'created_at', 'table')
    search_fields = ('table__table_number', 'created_by__username')
    ordering = ('-created_at',)
    inlines = [OrderItemInline]
    readonly_fields = ('subtotal',)
    
    def get_items_count(self, obj):
        return obj.get_items_count()
    get_items_count.short_description = 'Items'


@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'subtotal', 'tax_amount', 'total', 'status', 'generated_at')
    list_filter = ('status', 'generated_at', 'paid_at')
    search_fields = ('order__table__table_number',)
    ordering = ('-generated_at',)
    readonly_fields = ('subtotal', 'tax_amount', 'total', 'generated_at', 'paid_at')
