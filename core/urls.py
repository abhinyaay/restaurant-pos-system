"""
URL configuration for core app.
"""

from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),
    
    # Tables
    path('tables/', views.table_list, name='table_list'),
    path('tables/create/', views.table_create, name='table_create'),
    path('tables/<int:pk>/edit/', views.table_edit, name='table_edit'),
    path('tables/<int:pk>/delete/', views.table_delete, name='table_delete'),
    path('tables/<int:pk>/status/', views.table_update_status, name='table_update_status'),
    
    # Menu
    path('menu/', views.menu_list, name='menu_list'),
    path('menu/create/', views.menu_create, name='menu_create'),
    path('menu/<int:pk>/edit/', views.menu_edit, name='menu_edit'),
    path('menu/<int:pk>/delete/', views.menu_delete, name='menu_delete'),
    path('menu/<int:pk>/toggle/', views.menu_toggle_availability, name='menu_toggle_availability'),
    
    # Orders
    path('orders/', views.order_list, name='order_list'),
    path('orders/create/', views.order_create, name='order_create'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('orders/<int:pk>/edit/', views.order_edit, name='order_edit'),
    path('orders/<int:pk>/status/', views.order_update_status, name='order_update_status'),
    
    # Billing
    path('bills/', views.bill_list, name='bill_list'),
    path('bills/generate/<int:order_id>/', views.bill_generate, name='bill_generate'),
    path('bills/<int:pk>/', views.bill_detail, name='bill_detail'),
    path('bills/<int:pk>/pay/', views.bill_mark_paid, name='bill_mark_paid'),
    path('bills/<int:pk>/pdf/', views.bill_generate_pdf, name='bill_pdf'),
    
    # Reports
    path('reports/', views.reports_dashboard, name='reports_dashboard'),
    
    # Kitchen
    path('kitchen/', views.kitchen_display, name='kitchen_display'),
]
