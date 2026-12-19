from django.conf import settings
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.core.models import UUIDTimeStampedModel


class Organization(UUIDTimeStampedModel):
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField(blank=True)
    website = models.URLField(blank=True)
    timezone = models.CharField(max_length=64, default='UTC')
    logo = models.ImageField(
        upload_to='organization-logos/%Y/%m/',
        blank=True,
        null=True,
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='owned_organizations',
    )

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name


@receiver(post_delete, sender=Organization)
def delete_organization_logo(sender, instance, **kwargs):
    if instance.logo:
        instance.logo.delete(save=False)


class OrganizationMember(UUIDTimeStampedModel):
    class Role(models.TextChoices):
        OWNER = 'owner', 'Owner'
        ADMIN = 'admin', 'Admin'
        PROJECT_MANAGER = 'project_manager', 'Project Manager'
        MEMBER = 'member', 'Member'
        GUEST = 'guest', 'Guest'

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='members',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='organization_memberships',
    )
    role = models.CharField(
        max_length=20,
        choices=Role,
        default=Role.MEMBER,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('organization', 'user'),
                name='unique_organization_member',
            ),
        ]
        ordering = ('organization', 'created_at')

    def __str__(self):
        return f'{self.user.email} - {self.organization.name}'
