from django.conf import settings
from django.db import models

from apps.core.models import UUIDTimeStampedModel


class Notification(UUIDTimeStampedModel):
    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    event_type = models.CharField(max_length=50)
    title = models.CharField(max_length=200)
    message = models.CharField(max_length=500)
    data = models.JSONField(default=dict)
    read_at = models.DateTimeField(blank=True, null=True)
    email_sent_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ('-created_at', '-id')
        indexes = [
            models.Index(
                fields=('recipient', 'read_at', '-created_at'),
                name='notif_user_read_date_idx',
            ),
            models.Index(
                fields=('organization', '-created_at'),
                name='notif_org_date_idx',
            ),
        ]
