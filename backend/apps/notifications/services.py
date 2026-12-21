import logging
from functools import partial

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.db import transaction

from apps.organizations.models import OrganizationMember
from apps.tasks.models import TaskAssignee

from .models import Notification

logger = logging.getLogger(__name__)


def serialize_notification(notification):
    return {
        'id': str(notification.id),
        'organization': str(notification.organization_id),
        'event_type': notification.event_type,
        'title': notification.title,
        'message': notification.message,
        'data': notification.data,
        'read_at': (
            notification.read_at.isoformat()
            if notification.read_at else None
        ),
        'created_at': notification.created_at.isoformat(),
    }


def create_notification(
    *,
    organization,
    event_type,
    title,
    message,
    recipient=None,
    recipient_id=None,
    data=None,
):
    if recipient is None and recipient_id is None:
        raise ValueError('A notification recipient is required.')
    if event_type != 'organization_invitation':
        user_id = recipient.pk if recipient is not None else recipient_id
        if not OrganizationMember.objects.filter(
            organization=organization,
            user_id=user_id,
        ).exists():
            raise ValueError(
                'Notification recipients must belong to the organization.'
            )
    notification_data = {
        'organization': organization,
        'event_type': event_type,
        'title': title,
        'message': message,
        'data': data or {},
    }
    if recipient is not None:
        notification_data['recipient'] = recipient
    else:
        notification_data['recipient_id'] = recipient_id
    notification = Notification.objects.create(**notification_data)
    transaction.on_commit(partial(publish_notification, notification.id))
    return notification


def notify_task_status_changed(task, actor, previous_status):
    if task.status == previous_status:
        return
    assignees = TaskAssignee.objects.filter(
        task=task,
        user__organization_memberships__organization=task.project.organization,
    ).exclude(
        user_id=actor.id,
    ).select_related('user')
    for assignee in assignees:
        create_notification(
            organization=task.project.organization,
            recipient=assignee.user,
            event_type='task_status_changed',
            title='Task status changed',
            message=f'{task.key} is now {task.get_status_display()}.',
            data={
                'task_id': str(task.id),
                'project_id': str(task.project_id),
                'status': task.status,
            },
        )


def publish_notification(notification_id):
    from .tasks import send_notification_email

    try:
        notification = Notification.objects.select_related(
            'organization',
        ).get(pk=notification_id)
    except Notification.DoesNotExist:
        logger.warning(
            'Notification %s no longer exists; skipping delivery.',
            notification_id,
        )
        return

    if (
        settings.NOTIFICATION_EMAILS_ENABLED
        and notification.event_type != 'organization_invitation'
    ):
        try:
            send_notification_email.delay(str(notification_id))
        except Exception:
            logger.exception(
                'Could not enqueue email for notification %s.',
                notification_id,
            )

    try:
        channel_layer = get_channel_layer()
        if channel_layer is None:
            return
        async_to_sync(channel_layer.group_send)(
            f'notifications.user.{notification.recipient_id}',
            {
                'type': 'notification.created',
                'notification': serialize_notification(notification),
            },
        )
    except Exception:
        logger.exception(
            'Could not publish notification %s to its WebSocket group.',
            notification_id,
        )
