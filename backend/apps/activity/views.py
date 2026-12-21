from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.generics import ListAPIView
from config.pagination import SingleQueryPageNumberPagination
from apps.organizations.models import OrganizationMember
from apps.organizations.permissions import (
    get_org_and_membership,
    require_management,
)
from apps.projects.models import Project
from apps.projects.permissions import require_project_access
from apps.tasks.models import Task
from apps.tasks.permissions import require_task_access

from .models import Activity
from .serializers import ActivitySerializer


class ActivityFeedQuerySerializer(serializers.Serializer):
    project_id = serializers.UUIDField(required=False)
    task_id = serializers.UUIDField(required=False)
    action = serializers.CharField(required=False, max_length=60)
    target_type = serializers.CharField(required=False, max_length=40)


from rest_framework.permissions import IsAuthenticated


class OrganizationAuditLogPagination(SingleQueryPageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 50


class OrganizationActivityFeedView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ActivitySerializer

    def get_queryset(self):
        organization, membership = get_org_and_membership(
            self.kwargs['organization_id'],
            self.request.user,
        )
        filters = ActivityFeedQuerySerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        values = filters.validated_data

        queryset = Activity.objects.filter(
            organization=organization,
        ).select_related('actor', 'project', 'task')
        if project_id := values.get('project_id'):
            project = get_object_or_404(
                Project,
                pk=project_id,
                organization=organization,
                deleted_at__isnull=True,
            )
            require_project_access(project, membership)
            queryset = queryset.filter(project=project)
            if task_id := values.get('task_id'):
                task = get_object_or_404(
                    Task,
                    pk=task_id,
                    project=project,
                    deleted_at__isnull=True,
                )
                queryset = queryset.filter(task=task)
        elif task_id := values.get('task_id'):
            task = get_object_or_404(
                Task,
                pk=task_id,
                project__organization=organization,
                deleted_at__isnull=True,
            )
            require_task_access(task, membership)
            queryset = queryset.filter(task=task)
        else:
            queryset = queryset.filter(
                Q(project__isnull=True, task__isnull=True)
                | Q(project__project_manager=self.request.user)
                | Q(project__members__user=self.request.user)
                | Q(
                    organization__members__user=self.request.user,
                    organization__members__role__in={
                        OrganizationMember.Role.OWNER,
                        OrganizationMember.Role.ADMIN,
                        OrganizationMember.Role.PROJECT_MANAGER,
                    },
                )
            ).distinct()

        if action := values.get('action'):
            queryset = queryset.filter(action=action)
        if target_type := values.get('target_type'):
            queryset = queryset.filter(target_type=target_type)
        return queryset


class OrganizationAuditLogView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ActivitySerializer
    pagination_class = OrganizationAuditLogPagination

    def get_queryset(self):
        organization, membership = get_org_and_membership(
            self.kwargs['organization_id'],
            self.request.user,
        )
        require_management(membership)
        filters = ActivityFeedQuerySerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        values = filters.validated_data
        queryset = Activity.objects.filter(
            organization=organization,
        ).select_related('actor', 'project', 'task')
        if action := values.get('action'):
            queryset = queryset.filter(action=action)
        if target_type := values.get('target_type'):
            queryset = queryset.filter(target_type=target_type)
        return queryset
