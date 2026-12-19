from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import ListAPIView, ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import enforce_csrf
from apps.organizations.permissions import require_member
from apps.projects.models import Project

from .models import Task, TaskActivity
from .permissions import (
    get_task_or_404,
    require_task_access,
    require_task_management,
)
from .serializers import (
    TaskActivitySerializer,
    TaskSerializer,
)


class TaskListCreateView(ListCreateAPIView):
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Task.objects.filter(
            deleted_at__isnull=True,
        ).select_related(
            'project',
            'project__organization',
            'created_by',
        )
        project_id = self.request.query_params.get('project_id')
        if project_id:
            project = get_object_or_404(Project, pk=project_id)
            membership = require_member(
                project.organization,
                self.request.user,
            )
            require_task_access(
                Task(project=project),
                membership,
            )
            queryset = queryset.filter(project=project)
        else:
            queryset = queryset.filter(
                Q(project__project_manager=self.request.user)
                | Q(project__members__user=self.request.user)
                | Q(
                    project__organization__members__user=self.request.user,
                    project__organization__members__role__in={
                        'owner',
                        'admin',
                        'project_manager',
                    },
                )
            ).distinct()

        status_filter = self.request.query_params.get('status')
        priority_filter = self.request.query_params.get('priority')
        search = self.request.query_params.get('search')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if priority_filter:
            queryset = queryset.filter(priority=priority_filter)
        if search:
            queryset = queryset.filter(
                title__icontains=search,
            ) | queryset.filter(
                description__icontains=search,
            )

        ordering = self.request.query_params.get('ordering')
        allowed_ordering = {
            'created_at',
            '-created_at',
            'due_date',
            '-due_date',
            'priority',
            '-priority',
            'title',
            '-title',
        }
        if ordering in allowed_ordering:
            queryset = queryset.order_by(ordering)
        return queryset

    @enforce_csrf
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class TaskDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_context(self, task_id):
        task = get_task_or_404(task_id)
        membership = require_member(
            task.project.organization,
            self.request.user,
        )
        require_task_access(task, membership)
        return task, membership

    def get(self, request, task_id):
        task, _ = self.get_context(task_id)
        return Response(TaskSerializer(
            task,
            context={'request': request},
        ).data)

    @enforce_csrf
    def patch(self, request, task_id):
        task, membership = self.get_context(task_id)
        require_task_management(task, membership)
        serializer = TaskSerializer(
            task,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(TaskSerializer(
            task,
            context={'request': request},
        ).data)

    @enforce_csrf
    def delete(self, request, task_id):
        task, membership = self.get_context(task_id)
        require_task_management(task, membership)
        task.deleted_at = timezone.now()
        task.save(update_fields=['deleted_at', 'updated_at'])
        TaskActivity.objects.create(
            task=task,
            actor=request.user,
            action='deleted',
            changes={'deleted_at': task.deleted_at.isoformat()},
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TaskActivityListView(ListAPIView):
    serializer_class = TaskActivitySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        task = get_task_or_404(self.kwargs['task_id'])
        membership = require_member(
            task.project.organization,
            self.request.user,
        )
        require_task_access(task, membership)
        return TaskActivity.objects.filter(
            task=task,
        ).select_related('actor')
