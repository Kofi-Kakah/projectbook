from django.conf import settings
from django.db import models
from django.db.models.signals import post_delete, post_save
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


@receiver([post_save, post_delete], sender=OrganizationMember)
def clear_cached_org_membership(sender, instance, **kwargs):
    from .permissions import invalidate_membership_cache

    invalidate_membership_cache(instance.organization_id, instance.user_id)


@receiver([post_save, post_delete], sender=Organization)
def clear_cached_org_memberships(sender, instance, **kwargs):
    from .permissions import invalidate_membership_cache

    for user_id in OrganizationMember.objects.filter(
        organization_id=instance.pk,
    ).values_list('user_id', flat=True):
        invalidate_membership_cache(instance.pk, user_id)
