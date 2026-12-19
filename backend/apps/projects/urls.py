from django.urls import path

from .views import (
    ProjectActivityListView,
    ProjectDetailView,
    ProjectListCreateView,
    ProjectStatusView,
)

urlpatterns = [
    path('', ProjectListCreateView.as_view(), name='project-list-create'),
    path(
        '<uuid:project_id>/',
        ProjectDetailView.as_view(),
        name='project-detail',
    ),
    path(
        '<uuid:project_id>/activities/',
        ProjectActivityListView.as_view(),
        name='project-activities',
    ),
    path(
        '<uuid:project_id>/<str:action>/',
        ProjectStatusView.as_view(),
        name='project-status',
    ),
]
