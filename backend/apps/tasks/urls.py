from django.urls import path

from apps.files.views import (
    TaskAttachmentDetailView,
    TaskAttachmentListCreateView,
)

from .views import (
    TaskActivityListView,
    TaskAssigneeDetailView,
    TaskAssigneeListCreateView,
    TaskDependencyDetailView,
    TaskDependencyListCreateView,
    TaskDetailView,
    TaskListCreateView,
    TaskMoveView,
    TaskSubtaskListCreateView,
)

urlpatterns = [
    path('', TaskListCreateView.as_view(), name='task-list-create'),
    path(
        '<uuid:task_id>/move/',
        TaskMoveView.as_view(),
        name='task-move',
    ),
    path(
        '<uuid:task_id>/',
        TaskDetailView.as_view(),
        name='task-detail',
    ),
    path(
        '<uuid:task_id>/activities/',
        TaskActivityListView.as_view(),
        name='task-activities',
    ),
    path(
        '<uuid:task_id>/attachments/',
        TaskAttachmentListCreateView.as_view(),
        name='task-attachments',
    ),
    path(
        '<uuid:task_id>/attachments/<uuid:attachment_id>/',
        TaskAttachmentDetailView.as_view(),
        name='task-attachment-detail',
    ),
    path(
        '<uuid:task_id>/assignees/',
        TaskAssigneeListCreateView.as_view(),
        name='task-assignees',
    ),
    path(
        '<uuid:task_id>/assignees/<uuid:user_id>/',
        TaskAssigneeDetailView.as_view(),
        name='task-assignee-detail',
    ),
    path(
        '<uuid:task_id>/dependencies/',
        TaskDependencyListCreateView.as_view(),
        name='task-dependencies',
    ),
    path(
        '<uuid:task_id>/dependencies/<uuid:depends_on_id>/',
        TaskDependencyDetailView.as_view(),
        name='task-dependency-detail',
    ),
    path(
        '<uuid:task_id>/subtasks/',
        TaskSubtaskListCreateView.as_view(),
        name='task-subtasks',
    ),
]
