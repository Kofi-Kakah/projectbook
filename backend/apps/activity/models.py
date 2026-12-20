from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import UUIDTimeStampedModel


class Activity(UUIDTimeStampedModel):
    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.CASCADE,
        related_name='activity_feed',
    )
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.SET_NULL,
        related_name='feed_activities',
        blank=True,
        null=True,
    )
    task = models.ForeignKey(
        'tasks.Task',
        on_delete=models.SET_NULL,
        related_name='feed_activities',
        blank=True,
        null=True,
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='activity_feed_entries',
        blank=True,
        null=True,
    )
    action = models.CharField(max_length=60)
    target_type = models.CharField(max_length=40)
    target_id = models.UUIDField(blank=True, null=True)
    changes = models.JSONField(default=dict)

    class Meta:
        ordering = ('-created_at', '-id')
        indexes = [
            models.Index(
                fields=('organization', '-created_at'),
                name='activity_org_date_idx',
            ),
            models.Index(
                fields=('project', '-created_at'),
                name='activity_project_date_idx',
            ),
            models.Index(
                fields=('task', '-created_at'),
                name='activity_task_date_idx',
            ),
        ]

    def clean(self):
        super().clean()
        if (
            self.project_id
            and self.project.organization_id != self.organization_id
        ):
            raise ValidationError({
                'project': 'Project must belong to the activity organization.',
            })
        if self.task_id:
            if self.task.project.organization_id != self.organization_id:
                raise ValidationError({
                    'task': 'Task must belong to the activity organization.',
                })
            if self.project_id and self.task.project_id != self.project_id:
                raise ValidationError({
                    'task': 'Task must belong to the activity project.',
                })
