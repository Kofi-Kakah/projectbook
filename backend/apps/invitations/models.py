from django.conf import settings
from django.db import models

from apps.core.models import UUIDTimeStampedModel


class OrganizationInvitation(UUIDTimeStampedModel):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ACCEPTED = 'accepted', 'Accepted'
        REJECTED = 'rejected', 'Rejected'
        REVOKED = 'revoked', 'Revoked'

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.CASCADE,
        related_name='invitations',
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='sent_organization_invitations',
    )
    email = models.EmailField()
    role = models.CharField(
        max_length=20,
        choices=[
            ('admin', 'Admin'),
            ('project_manager', 'Project Manager'),
            ('member', 'Member'),
            ('guest', 'Guest'),
        ],
        default='member',
    )
    token_hash = models.CharField(max_length=64, unique=True)
    status = models.CharField(
        max_length=20,
        choices=Status,
        default=Status.PENDING,
    )
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(blank=True, null=True)
    rejected_at = models.DateTimeField(blank=True, null=True)
    revoked_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('organization', 'email'),
                condition=models.Q(status='pending'),
                name='unique_pending_organization_invitation',
            ),
        ]
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.email} -> {self.organization.name}'
