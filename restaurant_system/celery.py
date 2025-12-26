"""
Celery configuration for restaurant_system project.
"""

import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'restaurant_system.settings')

app = Celery('restaurant_system')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Celery Beat schedule for periodic tasks
app.conf.beat_schedule = {
    'auto-close-abandoned-tables': {
        'task': 'core.tasks.auto_close_abandoned_tables',
        'schedule': crontab(minute='*/30'),  # Run every 30 minutes
    },
    'alert-pending-bills': {
        'task': 'core.tasks.alert_pending_bills',
        'schedule': crontab(minute='*/15'),  # Run every 15 minutes
    },
}
