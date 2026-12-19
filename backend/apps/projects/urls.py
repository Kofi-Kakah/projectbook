from django.urls import path

from .views import (
    ProjectActivityListView,
    ProjectDetailView,
    ProjectListCreateView,
    ProjectMemberDetailView,
    ProjectMemberListCreateView,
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
        '<uuid:project_id>/members/',
        ProjectMemberListCreateView.as_view(),
        name='project-members',
    ),
    path(
        '<uuid:project_id>/members/<uuid:user_id>/',
        ProjectMemberDetailView.as_view(),
        name='project-member-detail',
    ),
    path(
        '<uuid:project_id>/<str:action>/',
        ProjectStatusView.as_view(),
        name='project-status',
    ),
]
