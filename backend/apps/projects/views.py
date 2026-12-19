from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import ListAPIView, ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import enforce_csrf
from apps.organizations.models import Organization
from apps.organizations.permissions import require_member

from .models import Project, ProjectActivity
from .permissions import (
    get_project_or_404,
    require_project_management,
)
from .serializers import (
    ProjectActivitySerializer,
    ProjectSerializer,
)


class ProjectListCreateView(ListCreateAPIView):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Project.objects.filter(
            deleted_at__isnull=True,
        ).select_related(
            'organization',
            'project_manager',
            'created_by',
        )
        organization_id = self.request.query_params.get('organization_id')
        if organization_id:
            organization = get_object_or_404(Organization, pk=organization_id)
            require_member(organization, self.request.user)
            queryset = queryset.filter(organization=organization)
        else:
            queryset = queryset.filter(
                organization__members__user=self.request.user,
            ).distinct()
        return queryset

    @enforce_csrf
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class ProjectDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_context(self, project_id):
        project = get_project_or_404(project_id)
        membership = require_member(
            project.organization,
            self.request.user,
        )
        return project, membership

    def get(self, request, project_id):
        project, _ = self.get_context(project_id)
        return Response(ProjectSerializer(
            project,
            context={
                'request': request,
                'organization': project.organization,
            },
        ).data)

    @enforce_csrf
    def patch(self, request, project_id):
        project, membership = self.get_context(project_id)
        require_project_management(membership)
        serializer = ProjectSerializer(
            project,
            data=request.data,
            partial=True,
            context={
                'request': request,
                'organization': project.organization,
            },
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ProjectSerializer(
            project,
            context={
                'request': request,
                'organization': project.organization,
            },
        ).data)

    @enforce_csrf
    def delete(self, request, project_id):
        project, membership = self.get_context(project_id)
        require_project_management(membership)
        project.deleted_at = timezone.now()
        project.save(update_fields=['deleted_at', 'updated_at'])
        ProjectActivity.objects.create(
            project=project,
            actor=request.user,
            action='deleted',
            changes={'deleted_at': project.deleted_at.isoformat()},
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjectStatusView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    @enforce_csrf
    def post(self, request, project_id, action):
        if action not in {'archive', 'restore'}:
            raise Http404
        project = get_project_or_404(project_id)
        membership = require_member(
            project.organization,
            request.user,
        )
        require_project_management(membership)

        if action == 'archive':
            project.archived_at = timezone.now()
            activity_action = 'archived'
        else:
            project.archived_at = None
            activity_action = 'restored'
        project.save(update_fields=['archived_at', 'updated_at'])
        ProjectActivity.objects.create(
            project=project,
            actor=request.user,
            action=activity_action,
            changes={'archived_at': (
                project.archived_at.isoformat()
                if project.archived_at else None
            )},
        )
        return Response(ProjectSerializer(
            project,
            context={
                'request': request,
                'organization': project.organization,
            },
        ).data)


class ProjectActivityListView(ListAPIView):
    serializer_class = ProjectActivitySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        project = get_project_or_404(self.kwargs['project_id'])
        require_member(project.organization, self.request.user)
        return ProjectActivity.objects.filter(
            project=project,
        ).select_related('actor')
