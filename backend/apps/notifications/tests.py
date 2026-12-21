from asgiref.sync import async_to_sync, sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TransactionTestCase, override_settings
from rest_framework_simplejwt.tokens import AccessToken

from apps.organizations.models import Organization, OrganizationMember
from config.asgi import application

from .models import Notification
from .services import create_notification
from .tasks import send_notification_email

User = get_user_model()

IN_MEMORY_CHANNELS = {
    'default': {
        'BACKEND': 'channels.layers.InMemoryChannelLayer',
    },
}


@override_settings(
    CHANNEL_LAYERS=IN_MEMORY_CHANNELS,
    NOTIFICATION_EMAILS_ENABLED=False,
)
class NotificationWebSocketTests(TransactionTestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='notification-user@example.com',
            username='notification-user',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.organization = Organization.objects.create(
            name='Notification Team',
            slug='notification-team',
            owner=self.user,
        )
        OrganizationMember.objects.create(
            organization=self.organization,
            user=self.user,
            role=OrganizationMember.Role.OWNER,
        )

    def create_notification(self, *, title='You were mentioned'):
        return create_notification(
            organization=self.organization,
            recipient=self.user,
            event_type='comment_mention',
            title=title,
            message='A teammate mentioned you.',
            data={'comment_id': 'example-comment'},
        )

    def test_websocket_requires_a_valid_access_token(self):
        async def connect_without_token():
            communicator = WebsocketCommunicator(
                application,
                '/ws/notifications/',
                headers=[(b'origin', b'http://localhost')],
            )
            return await communicator.connect()

        connected, close_code = async_to_sync(connect_without_token)()
        self.assertFalse(connected)
        self.assertEqual(close_code, 4401)

    def test_authenticated_socket_receives_unread_and_live_notifications(self):
        self.create_notification()
        token = str(AccessToken.for_user(self.user))

        async def exercise_socket():
            communicator = WebsocketCommunicator(
                application,
                '/ws/notifications/',
                headers=[(b'origin', b'http://localhost')],
                subprotocols=[f'jwt.{token}'],
            )
            connected, _ = await communicator.connect()
            self.assertTrue(connected)
            initial = await communicator.receive_json_from()

            await communicator.disconnect()
            return initial

        initial = async_to_sync(exercise_socket)()
        self.assertEqual(initial['type'], 'notifications.unread')
        self.assertEqual(len(initial['notifications']), 1)
        self.assertEqual(
            initial['notifications'][0]['data']['comment_id'],
            'example-comment',
        )

    def test_notification_is_persisted_and_published_to_user_group(self):
        token = str(AccessToken.for_user(self.user))

        async def exercise_socket():
            communicator = WebsocketCommunicator(
                application,
                '/ws/notifications/',
                headers=[(b'origin', b'http://localhost')],
                subprotocols=[f'jwt.{token}'],
            )
            connected, _ = await communicator.connect()
            self.assertTrue(connected)
            initial = await communicator.receive_json_from()
            await sync_to_async(self.create_notification)(
                title='Task assigned to you'
            )
            pushed = await communicator.receive_json_from()
            await communicator.disconnect()
            return initial, pushed

        initial, pushed = async_to_sync(exercise_socket)()
        self.assertEqual(initial['notifications'], [])
        self.assertEqual(pushed['type'], 'notification.created')
        self.assertEqual(pushed['notification']['event_type'], 'comment_mention')
        self.assertEqual(Notification.objects.count(), 1)

    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        DEFAULT_FROM_EMAIL='notifications@example.com',
        NOTIFICATION_EMAILS_ENABLED=True,
    )
    def test_email_task_sends_and_marks_the_notification_once(self):
        notification = Notification.objects.create(
            organization=self.organization,
            recipient=self.user,
            event_type='task_assigned',
            title='Task assigned to you',
            message='You were assigned to VIS-1.',
            data={
                'project_id': 'visible-project',
                'task_id': 'visible-task',
            },
        )

        result = send_notification_email.run(str(notification.id))

        self.assertTrue(result)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('You were assigned to VIS-1.', mail.outbox[0].body)
        self.assertIn('/tasks/visible-task', mail.outbox[0].body)
        notification.refresh_from_db()
        self.assertIsNotNone(notification.email_sent_at)
        self.assertFalse(send_notification_email.run(str(notification.id)))
        self.assertEqual(len(mail.outbox), 1)
