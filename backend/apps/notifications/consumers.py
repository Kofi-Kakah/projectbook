from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.db.models import Q

from .models import Notification
from .services import serialize_notification


@database_sync_to_async
def get_unread_notifications(user_id):
    notifications = Notification.objects.filter(
        recipient_id=user_id,
        read_at__isnull=True,
    ).filter(
        Q(event_type='organization_invitation')
        | Q(organization__members__user_id=user_id)
    ).select_related('organization')[:50]
    return [serialize_notification(item) for item in notifications]


class NotificationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get('user')
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4401)
            return
        self.group_name = f'notifications.user.{self.user.id}'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send_json({
            'type': 'notifications.unread',
            'notifications': await get_unread_notifications(self.user.id),
        })

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name,
            )

    async def notification_created(self, event):
        await self.send_json({
            'type': 'notification.created',
            'notification': event['notification'],
        })
