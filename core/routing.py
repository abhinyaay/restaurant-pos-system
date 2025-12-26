"""
WebSocket URL routing for Django Channels.
"""

from django.urls import path
from . import consumers

websocket_urlpatterns = [
    path('ws/tables/', consumers.TableStatusConsumer.as_asgi()),
    path('ws/kitchen/', consumers.KitchenConsumer.as_asgi()),
]
