from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import enforce_csrf
from apps.activity.services import record_activity
from apps.organizations.permissions import require_member
from apps.projects.permissions import get_project_or_404, require_project_access
from apps.tasks.permissions import get_task_or_404, require_task_access

from .models import Comment
from .permissions import require_comment_access, require_comment_management
from .serializers import CommentSerializer


def get_comment_or_404(comment_id):
    return get_object_or_404(
        Comment.objects.select_related(
            'project',
            'project__organization',
            'author',
            'task',
        ).prefetch_related('mentions'),
        pk=comment_id,
    )


class ResourceCommentListCreateView(ListCreateAPIView):
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]
    resource_kind = None

    def get_resource(self):
        cached = getattr(self, '_resource_ctx', None)
        if cached is not None:
            return cached
        if self.resource_kind == 'task':
            task = get_task_or_404(self.kwargs['task_id'])
            membership = require_member(
                task.project.organization,
                self.request.user,
            )
            require_task_access(task, membership)
            ctx = (task.project, task, membership)
        else:
            project = get_project_or_404(self.kwargs['project_id'])
            membership = require_member(project.organization, self.request.user)
            require_project_access(project, membership)
            ctx = (project, None, membership)
        self._resource_ctx = ctx
        return ctx

    def get_serializer_context(self):
        context = super().get_serializer_context()
        project, task, _ = self.get_resource()
        context.update({'project': project, 'task': task})
        return context

    def get_queryset(self):
        project, task, _ = self.get_resource()
        queryset = Comment.objects.filter(project=project).select_related(
            'author',
        ).prefetch_related('mentions')
        if self.resource_kind == 'task':
            return queryset.filter(task=task)
        return queryset.filter(task__isnull=True)

    @enforce_csrf
    def post(self, request, *args, **kwargs):
        return self.create(request, *args, **kwargs)

    def perform_create(self, serializer):
        comment = serializer.save()
        record_activity(
            organization=comment.project.organization,
            actor=self.request.user,
            action='comment_created',
            target_type='comment',
            target_id=comment.id,
            project=comment.project,
            task=comment.task,
        )


class ProjectCommentListCreateView(ResourceCommentListCreateView):
    resource_kind = 'project'


class TaskCommentListCreateView(ResourceCommentListCreateView):
    resource_kind = 'task'


class CommentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object_and_membership(self, comment_id, user):
        comment = get_comment_or_404(comment_id)
        membership = require_comment_access(comment, user)
        return comment, membership

    def get(self, request, comment_id):
        comment, _ = self.get_object_and_membership(
            comment_id,
            request.user,
        )
        return Response(CommentSerializer(comment).data)

    @enforce_csrf
    def patch(self, request, comment_id):
        comment, membership = self.get_object_and_membership(
            comment_id,
            request.user,
        )
        require_comment_management(comment, request.user, membership)
        serializer = CommentSerializer(
            comment,
            data=request.data,
            partial=True,
            context={
                'request': request,
                'project': comment.project,
                'task': comment.task,
            },
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        serializer.instance.refresh_from_db()
        record_activity(
            organization=comment.project.organization,
            actor=request.user,
            action='comment_updated',
            target_type='comment',
            target_id=comment.id,
            project=comment.project,
            task=comment.task,
        )
        return Response(serializer.data)

    @enforce_csrf
    def delete(self, request, comment_id):
        comment, membership = self.get_object_and_membership(
            comment_id,
            request.user,
        )
        require_comment_management(comment, request.user, membership)
        record_activity(
            organization=comment.project.organization,
            actor=request.user,
            action='comment_deleted',
            target_type='comment',
            target_id=comment.id,
            project=comment.project,
            task=comment.task,
        )
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
