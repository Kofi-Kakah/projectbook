from django.conf import settings
from django.urls import path

from .consumers import NotificationConsumer

websocket_urlpatterns = [
    path(
        f'{settings.WEBSOCKET_PATH.strip("/")}/notifications/',
        NotificationConsumer.as_asgi(),
    ),
]
