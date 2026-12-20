from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import UUIDTimeStampedModel


class Comment(UUIDTimeStampedModel):
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='comments',
    )
    task = models.ForeignKey(
        'tasks.Task',
        on_delete=models.CASCADE,
        related_name='comments',
        blank=True,
        null=True,
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='comments',
        blank=True,
        null=True,
    )
    body = models.TextField(max_length=10000)

    class Meta:
        ordering = ('created_at',)
        indexes = [
            models.Index(fields=('project', 'created_at')),
            models.Index(fields=('task', 'created_at')),
        ]

    def clean(self):
        super().clean()
        if self.task_id and self.task.project_id != self.project_id:
            raise ValidationError({
                'task': 'Task must belong to the selected project.',
            })


class CommentMention(UUIDTimeStampedModel):
    comment = models.ForeignKey(
        Comment,
        on_delete=models.CASCADE,
        related_name='mentions',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comment_mentions',
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('comment', 'user'),
                name='unique_comment_mention',
            ),
        ]
        ordering = ('created_at',)
