from django.conf import settings
from django.db import models

from apps.core.models import UUIDTimeStampedModel


class Project(UUIDTimeStampedModel):
    class Status(models.TextChoices):
        PLANNING = 'planning', 'Planning'
        ACTIVE = 'active', 'Active'
        ON_HOLD = 'on_hold', 'On Hold'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    class Priority(models.TextChoices):
        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'
        URGENT = 'urgent', 'Urgent'

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.CASCADE,
        related_name='projects',
    )
    name = models.CharField(max_length=150)
    key = models.CharField(max_length=20)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status,
        default=Status.PLANNING,
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority,
        default=Priority.MEDIUM,
    )
    start_date = models.DateField(blank=True, null=True)
    deadline = models.DateField(blank=True, null=True)
    project_manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='managed_projects',
        blank=True,
        null=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='created_projects',
        blank=True,
        null=True,
    )
    progress_percentage = models.PositiveSmallIntegerField(default=0)
    archived_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('organization', 'key'),
                name='unique_project_key_per_organization',
            ),
            models.CheckConstraint(
                condition=models.Q(progress_percentage__lte=100),
                name='project_progress_lte_100',
            ),
        ]
        indexes = [
            models.Index(
                fields=('organization', 'status'),
                name='project_org_status_idx',
            ),
            models.Index(
                fields=('organization', 'deadline'),
                name='project_org_deadline_idx',
            ),
            models.Index(
                fields=('organization', 'deleted_at', '-created_at'),
                name='project_org_live_created_idx',
            ),
            models.Index(
                fields=('project_manager', 'organization', 'deleted_at'),
                name='project_manager_org_live_idx',
            ),
        ]
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.key} - {self.name}'

    def save(self, *args, **kwargs):
        if self.status == self.Status.COMPLETED:
            self.progress_percentage = 100
        elif self.status in {
            self.Status.PLANNING,
            self.Status.CANCELLED,
        }:
            self.progress_percentage = 0
        super().save(*args, **kwargs)


class ProjectActivity(UUIDTimeStampedModel):
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='activities',
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='project_activities',
        blank=True,
        null=True,
    )
    action = models.CharField(max_length=50)
    changes = models.JSONField(default=dict)

    class Meta:
        ordering = ('-created_at',)


class ProjectMember(UUIDTimeStampedModel):
    class Role(models.TextChoices):
        PROJECT_MANAGER = 'project_manager', 'Project Manager'
        MEMBER = 'member', 'Member'
        GUEST = 'guest', 'Guest'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='members',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='project_memberships',
    )
    role = models.CharField(
        max_length=20,
        choices=Role,
        default=Role.MEMBER,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('project', 'user'),
                name='unique_project_member',
            ),
        ]
        ordering = ('project', 'created_at')

    def __str__(self):
        return f'{self.user.email} - {self.project.name}'
