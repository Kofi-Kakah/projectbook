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

from .models import Task, TaskActivity, TaskAssignee, TaskDependency
from .permissions import (
    get_task_or_404,
    require_task_access,
    require_task_management,
)
from .serializers import (
    TaskActivitySerializer,
    TaskAssigneeCreateSerializer,
    TaskAssigneeSerializer,
    TaskDependencyCreateSerializer,
    TaskDependencySerializer,
    TaskSerializer,
    TaskSubtaskCreateSerializer,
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


class TaskAssigneeListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_task(self):
        task = get_task_or_404(self.kwargs['task_id'])
        membership = require_member(
            task.project.organization,
            self.request.user,
        )
        require_task_access(task, membership)
        return task, membership

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return TaskAssigneeCreateSerializer
        return TaskAssigneeSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['task'] = self.get_task()[0]
        return context

    def get_queryset(self):
        task, _ = self.get_task()
        return TaskAssignee.objects.filter(
            task=task,
        ).select_related('user', 'assigned_by')

    @enforce_csrf
    def create(self, request, *args, **kwargs):
        task, membership = self.get_task()
        require_task_management(task, membership)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assignee = serializer.save()
        return Response(
            TaskAssigneeSerializer(
                assignee,
                context={'request': request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class TaskAssigneeDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @enforce_csrf
    def delete(self, request, task_id, user_id):
        task = get_task_or_404(task_id)
        membership = require_member(
            task.project.organization,
            request.user,
        )
        require_task_access(task, membership)
        require_task_management(task, membership)
        assignee = get_object_or_404(
            TaskAssignee.objects.select_related('user'),
            task=task,
            user_id=user_id,
        )
        assignee.delete()
        TaskActivity.objects.create(
            task=task,
            actor=request.user,
            action='assignee_removed',
            changes={'user_id': str(user_id)},
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TaskDependencyListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_task(self):
        task = get_task_or_404(self.kwargs['task_id'])
        membership = require_member(
            task.project.organization,
            self.request.user,
        )
        require_task_access(task, membership)
        return task, membership

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return TaskDependencyCreateSerializer
        return TaskDependencySerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['task'] = self.get_task()[0]
        return context

    def get_queryset(self):
        task, _ = self.get_task()
        return TaskDependency.objects.filter(
            task=task,
        ).select_related('depends_on')

    @enforce_csrf
    def create(self, request, *args, **kwargs):
        task, membership = self.get_task()
        require_task_management(task, membership)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dependency = serializer.save()
        TaskActivity.objects.create(
            task=task,
            actor=request.user,
            action='dependency_added',
            changes={'depends_on': str(dependency.depends_on_id)},
        )
        return Response(
            TaskDependencySerializer(
                dependency,
                context={'request': request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class TaskDependencyDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @enforce_csrf
    def delete(self, request, task_id, depends_on_id):
        task = get_task_or_404(task_id)
        membership = require_member(
            task.project.organization,
            request.user,
        )
        require_task_access(task, membership)
        require_task_management(task, membership)
        dependency = get_object_or_404(
            TaskDependency,
            task=task,
            depends_on_id=depends_on_id,
        )
        dependency.delete()
        TaskActivity.objects.create(
            task=task,
            actor=request.user,
            action='dependency_removed',
            changes={'depends_on': str(depends_on_id)},
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TaskSubtaskListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_parent(self):
        task = get_task_or_404(self.kwargs['task_id'])
        membership = require_member(
            task.project.organization,
            self.request.user,
        )
        require_task_access(task, membership)
        return task, membership

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return TaskSubtaskCreateSerializer
        return TaskSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['task'] = self.get_parent()[0]
        return context

    def get_queryset(self):
        parent, _ = self.get_parent()
        return Task.objects.filter(
            parent_task=parent,
            deleted_at__isnull=True,
        ).select_related('project', 'created_by')

    @enforce_csrf
    def create(self, request, *args, **kwargs):
        parent, membership = self.get_parent()
        require_task_management(parent, membership)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        subtask = serializer.save()
        return Response(
            TaskSerializer(
                subtask,
                context={'request': request},
            ).data,
            status=status.HTTP_201_CREATED,
        )
