from django.conf import settings
from django.db import models

from apps.core.models import UUIDTimeStampedModel


class Task(UUIDTimeStampedModel):
    class Status(models.TextChoices):
        TODO = 'todo', 'To Do'
        IN_PROGRESS = 'in_progress', 'In Progress'
        IN_REVIEW = 'in_review', 'In Review'
        COMPLETED = 'completed', 'Completed'

    class Priority(models.TextChoices):
        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'
        URGENT = 'urgent', 'Urgent'

    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='tasks',
    )
    parent_task = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        related_name='subtasks',
        blank=True,
        null=True,
    )
    title = models.CharField(max_length=200)
    key = models.CharField(max_length=30)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status,
        default=Status.TODO,
    )
    position = models.PositiveIntegerField(default=0)
    priority = models.CharField(
        max_length=20,
        choices=Priority,
        default=Priority.MEDIUM,
    )
    start_date = models.DateField(blank=True, null=True)
    due_date = models.DateField(blank=True, null=True)
    labels = models.JSONField(default=list)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='created_tasks',
        blank=True,
        null=True,
    )
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('project', 'key'),
                name='unique_task_key_per_project',
            ),
        ]
        indexes = [
            models.Index(
                fields=('project', 'status', 'position'),
                name='task_board_order_idx',
            ),
            models.Index(
                fields=('project', 'status'),
                name='task_project_status_idx',
            ),
            models.Index(
                fields=('project', 'priority'),
                name='task_project_priority_idx',
            ),
            models.Index(
                fields=('project', 'due_date'),
                name='task_project_due_idx',
            ),
        ]
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.key} - {self.title}'


class TaskActivity(UUIDTimeStampedModel):
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='activities',
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='task_activities',
        blank=True,
        null=True,
    )
    action = models.CharField(max_length=50)
    changes = models.JSONField(default=dict)

    class Meta:
        ordering = ('-created_at',)


class TaskAssignee(UUIDTimeStampedModel):
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='assignees',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='task_assignments',
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='task_assignments_made',
        blank=True,
        null=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('task', 'user'),
                name='unique_task_assignee',
            ),
        ]
        ordering = ('task', 'created_at')

    def __str__(self):
        return f'{self.user.email} - {self.task.key}'


class TaskDependency(UUIDTimeStampedModel):
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='dependencies',
    )
    depends_on = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='dependents',
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('task', 'depends_on'),
                name='unique_task_dependency',
            ),
            models.CheckConstraint(
                condition=~models.Q(task=models.F('depends_on')),
                name='task_dependency_not_self',
            ),
        ]
        ordering = ('task', 'created_at')

    def __str__(self):
        return f'{self.task.key} depends on {self.depends_on.key}'
