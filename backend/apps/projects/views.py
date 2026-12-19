from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import ListAPIView, ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import enforce_csrf
from apps.organizations.models import Organization
from apps.organizations.permissions import require_member

from .models import Project, ProjectActivity, ProjectMember
from .permissions import (
    get_project_or_404,
    require_project_access,
    require_project_management,
    require_project_member_management,
)
from .project_members import (
    ProjectMemberCreateSerializer,
    ProjectMemberSerializer,
    ProjectMemberUpdateSerializer,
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
        return queryset.filter(
            Q(project_manager=self.request.user)
            | Q(members__user=self.request.user)
            | Q(
                organization__members__user=self.request.user,
                organization__members__role__in={
                    'owner',
                    'admin',
                    'project_manager',
                },
            )
        ).distinct()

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
        require_project_access(project, membership)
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
        require_project_management(membership, project)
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
        require_project_management(membership, project)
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
        require_project_management(membership, project)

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
        organization_membership = require_member(
            project.organization,
            self.request.user,
        )
        require_project_access(project, organization_membership)
        return ProjectActivity.objects.filter(
            project=project,
        ).select_related('actor')


class ProjectMemberListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_project(self):
        project = get_project_or_404(self.kwargs['project_id'])
        organization_membership = require_member(
            project.organization,
            self.request.user,
        )
        require_project_access(project, organization_membership)
        return project, organization_membership

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ProjectMemberCreateSerializer
        return ProjectMemberSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['project'] = self.get_project()[0]
        return context

    def get_queryset(self):
        project, _ = self.get_project()
        return ProjectMember.objects.filter(
            project=project,
        ).select_related('user')

    @enforce_csrf
    def create(self, request, *args, **kwargs):
        project, organization_membership = self.get_project()
        require_project_member_management(
            project,
            organization_membership,
            request.user,
        )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        member = serializer.save()
        return Response(
            ProjectMemberSerializer(
                member,
                context={'request': request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class ProjectMemberDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_context(self, project_id, user_id):
        project = get_project_or_404(project_id)
        organization_membership = require_member(
            project.organization,
            self.request.user,
        )
        require_project_access(project, organization_membership)
        require_project_member_management(
            project,
            organization_membership,
            self.request.user,
        )
        target = get_object_or_404(
            ProjectMember.objects.select_related('user'),
            project=project,
            user_id=user_id,
        )
        return project, target

    @enforce_csrf
    def patch(self, request, project_id, user_id):
        project, target = self.get_context(project_id, user_id)
        serializer = ProjectMemberUpdateSerializer(
            target,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        new_role = serializer.validated_data['role']
        if (
            project.project_manager_id == target.user_id
            and new_role != ProjectMember.Role.PROJECT_MANAGER
        ):
            raise PermissionDenied(
                'The project manager must retain the project manager role.'
            )
        serializer.save()
        return Response(
            ProjectMemberSerializer(
                target,
                context={'request': request},
            ).data
        )

    @enforce_csrf
    def delete(self, request, project_id, user_id):
        project, target = self.get_context(project_id, user_id)
        if project.project_manager_id == target.user_id:
            raise PermissionDenied(
                'The project manager cannot be removed through this endpoint.'
            )
        target.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
