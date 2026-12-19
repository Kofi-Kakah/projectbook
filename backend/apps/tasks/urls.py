from django.urls import path

from .views import (
    TaskActivityListView,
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
]
