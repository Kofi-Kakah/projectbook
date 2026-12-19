from django.shortcuts import get_object_or_404

from apps.projects.permissions import (
    require_project_access,
    require_project_management,
)

from .models import Task


def get_task_or_404(task_id):
    return get_object_or_404(
        Task.objects.select_related(
            'project',
            'project__organization',
            'created_by',
        ),
        pk=task_id,
        deleted_at__isnull=True,
    )


def require_task_access(task, organization_membership):
    require_project_access(task.project, organization_membership)


def require_task_management(task, organization_membership):
    require_project_management(
        organization_membership,
        task.project,
    )
