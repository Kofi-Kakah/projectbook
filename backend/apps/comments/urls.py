from django.urls import path

from apps.files.views import (
    CommentAttachmentDetailView,
    CommentAttachmentListCreateView,
)

from .views import (
    CommentDetailView,
    ProjectCommentListCreateView,
    TaskCommentListCreateView,
)

urlpatterns = [
    path(
        'projects/<uuid:project_id>/comments/',
        ProjectCommentListCreateView.as_view(),
        name='project-comments',
    ),
    path(
        'tasks/<uuid:task_id>/comments/',
        TaskCommentListCreateView.as_view(),
        name='task-comments',
    ),
    path(
        '<uuid:comment_id>/attachments/',
        CommentAttachmentListCreateView.as_view(),
        name='comment-attachments',
    ),
    path(
        '<uuid:comment_id>/attachments/<uuid:attachment_id>/',
        CommentAttachmentDetailView.as_view(),
        name='comment-attachment-detail',
    ),
    path(
        '<uuid:comment_id>/',
        CommentDetailView.as_view(),
        name='comment-detail',
    ),
]
