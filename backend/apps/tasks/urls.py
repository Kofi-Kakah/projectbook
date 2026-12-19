from django.urls import path

from .views import (
    TaskActivityListView,
    TaskAssigneeDetailView,
    TaskAssigneeListCreateView,
    TaskDetailView,
    TaskListCreateView,
)

urlpatterns = [
    path('', TaskListCreateView.as_view(), name='task-list-create'),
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
        '<uuid:task_id>/assignees/',
        TaskAssigneeListCreateView.as_view(),
        name='task-assignees',
    ),
    path(
        '<uuid:task_id>/assignees/<uuid:user_id>/',
        TaskAssigneeDetailView.as_view(),
        name='task-assignee-detail',
    ),
]
