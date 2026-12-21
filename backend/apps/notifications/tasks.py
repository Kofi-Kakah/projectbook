from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from .models import Notification


def get_notification_url(notification):
    data = notification.data
    task_id = data.get('task_id')
    project_id = data.get('project_id')
    if task_id and project_id:
        return (
            f'{settings.FRONTEND_URL.rstrip("/")}/organizations/'
            f'{notification.organization_id}/projects/{project_id}/tasks/'
            f'{task_id}'
        )
    if project_id:
        return (
            f'{settings.FRONTEND_URL.rstrip("/")}/organizations/'
            f'{notification.organization_id}/projects/{project_id}'
        )
    return settings.FRONTEND_URL


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={'max_retries': 5},
)
def send_notification_email(self, notification_id):
    notification = Notification.objects.select_related(
        'organization',
        'recipient',
    ).filter(pk=notification_id).first()
    if notification is None or notification.email_sent_at:
        return False
    if (
        not settings.NOTIFICATION_EMAILS_ENABLED
        or notification.event_type == 'organization_invitation'
    ):
        return False

    message = '\n\n'.join((
        f'Hello {notification.recipient.username},',
        notification.message,
        f'Workspace: {notification.organization.name}',
        f'Open ProjectFlow: {get_notification_url(notification)}',
    ))
    sent_count = send_mail(
        subject=notification.title,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[notification.recipient.email],
        fail_silently=False,
    )
    if sent_count != 1:
        raise RuntimeError('Notification email was not accepted by the email backend.')
    Notification.objects.filter(
        pk=notification.pk,
        email_sent_at__isnull=True,
    ).update(email_sent_at=timezone.now())
    return True
