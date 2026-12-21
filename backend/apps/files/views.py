from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import enforce_csrf
from apps.activity.services import record_activity
from apps.comments.models import Comment
from apps.comments.permissions import (
    require_comment_access,
    require_comment_management,
)
from apps.comments.views import get_comment_or_404
from apps.organizations.models import Organization
from apps.organizations.permissions import require_member
from apps.projects.permissions import (
    get_project_or_404,
    require_project_access,
    require_project_management,
)
from apps.tasks.permissions import (
    get_task_or_404,
    require_task_access,
    require_task_management,
)

from .models import (
    CommentAttachment,
    ProjectAttachment,
    StoredFile,
    TaskAttachment,
)
from .permissions import require_file_management
from .serializers import (
    AttachmentCreateSerializer,
    CommentAttachmentCreateSerializer,
    CommentAttachmentSerializer,
    FileListQuerySerializer,
    FileUploadSerializer,
    ProjectAttachmentSerializer,
    StoredFileMetadataSerializer,
    StoredFileRenameSerializer,
    TaskAttachmentSerializer,
)
from .storage import get_private_storage

PREVIEWABLE_MIME_TYPES = {
    'application/pdf',
    'image/jpeg',
    'image/png',
    'image/webp',
}


def get_authorized_file(file_id, user):
    stored_file = get_authorized_file_record(file_id, user)
    storage = get_private_storage()
    if not storage.exists(stored_file.storage_key):
        raise Http404
    return stored_file, storage


def get_authorized_file_record(file_id, user):
    stored_file = get_object_or_404(
        StoredFile.objects.select_related('organization'),
        pk=file_id,
        deleted_at__isnull=True,
    )
    require_member(stored_file.organization, user)
    return stored_file


def make_file_response(stored_file, storage, *, as_attachment):
    try:
        file_object = storage.open(stored_file.storage_key, 'rb')
    except OSError as exc:
        raise Http404 from exc
    response = FileResponse(
        file_object,
        as_attachment=as_attachment,
        filename=stored_file.display_filename,
        content_type=stored_file.mime_type or 'application/octet-stream',
    )
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response


class FileUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @enforce_csrf
    def post(self, request):
        serializer = FileUploadSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        stored_file = serializer.save()
        record_activity(
            organization=stored_file.organization,
            actor=request.user,
            action='file_uploaded',
            target_type='file',
            target_id=stored_file.id,
            changes={
                'display_filename': stored_file.display_filename,
                'file_size': stored_file.file_size,
            },
        )
        return Response(
            StoredFileMetadataSerializer(stored_file).data,
            status=status.HTTP_201_CREATED,
        )


class FileListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = StoredFileMetadataSerializer

    def get_queryset(self):
        filters = FileListQuerySerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        values = filters.validated_data
        organization = get_object_or_404(
            Organization,
            pk=values['organization_id'],
        )
        require_member(organization, self.request.user)

        queryset = StoredFile.objects.filter(
            organization=organization,
            deleted_at__isnull=True,
        ).select_related('organization', 'uploaded_by')
        search = values.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(display_filename__icontains=search)
                | Q(original_filename__icontains=search)
            )
        if mime_type := values.get('mime_type', '').strip():
            queryset = queryset.filter(mime_type=mime_type)
        if extension := values.get('extension', '').strip().lower():
            queryset = queryset.filter(extension=extension)
        if uploaded_by := values.get('uploaded_by'):
            queryset = queryset.filter(uploaded_by=uploaded_by)
        return queryset.order_by(values['ordering'], 'id')


class FileDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, file_id):
        stored_file = get_authorized_file_record(file_id, request.user)
        return Response(StoredFileMetadataSerializer(stored_file).data)

    @enforce_csrf
    def patch(self, request, file_id):
        stored_file = get_authorized_file_record(file_id, request.user)
        membership = require_member(stored_file.organization, request.user)
        require_file_management(stored_file, request.user, membership)
        serializer = StoredFileRenameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        previous_filename = stored_file.display_filename
        stored_file.display_filename = serializer.validated_data[
            'display_filename'
        ]
        stored_file.save(update_fields=('display_filename', 'updated_at'))
        record_activity(
            organization=stored_file.organization,
            actor=request.user,
            action='file_renamed',
            target_type='file',
            target_id=stored_file.id,
            changes={
                'display_filename': {
                    'from': previous_filename,
                    'to': stored_file.display_filename,
                },
            },
        )
        return Response(StoredFileMetadataSerializer(stored_file).data)

    @enforce_csrf
    def delete(self, request, file_id):
        stored_file = get_authorized_file_record(file_id, request.user)
        membership = require_member(stored_file.organization, request.user)
        require_file_management(stored_file, request.user, membership)
        record_activity(
            organization=stored_file.organization,
            actor=request.user,
            action='file_deleted',
            target_type='file',
            target_id=stored_file.id,
            changes={'display_filename': stored_file.display_filename},
        )
        stored_file.deleted_at = timezone.now()
        stored_file.save(update_fields=('deleted_at', 'updated_at'))
        return Response(status=status.HTTP_204_NO_CONTENT)


class FileDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, file_id):
        stored_file, storage = get_authorized_file(file_id, request.user)
        signed_download = getattr(storage, 'signed_download_url', None)
        if signed_download:
            response = HttpResponseRedirect(signed_download(
                stored_file.storage_key,
                stored_file.display_filename,
                stored_file.mime_type or 'application/octet-stream',
            ))
            response['Cache-Control'] = 'private, no-store'
            response['Referrer-Policy'] = 'no-referrer'
            return response
        return make_file_response(stored_file, storage, as_attachment=True)


class FilePreviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, file_id):
        stored_file = get_object_or_404(
            StoredFile.objects.select_related('organization'),
            pk=file_id,
            deleted_at__isnull=True,
        )
        require_member(stored_file.organization, request.user)
        if stored_file.mime_type not in PREVIEWABLE_MIME_TYPES:
            return Response(
                {'detail': 'Preview is not supported for this file type.'},
                status=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            )
        storage = get_private_storage()
        if not storage.exists(stored_file.storage_key):
            raise Http404
        response = make_file_response(
            stored_file,
            storage,
            as_attachment=False,
        )
        response['Content-Security-Policy'] = 'sandbox'
        return response


class ResourceAttachmentListCreateView(ListAPIView):
    permission_classes = [IsAuthenticated]
    resource_kind = None

    def get_resource_context(self):
        cached = getattr(self, '_resource_ctx', None)
        if cached is not None:
            return cached
        if self.resource_kind == 'project':
            resource = get_project_or_404(self.kwargs['project_id'])
            organization = resource.organization
        else:
            resource = get_task_or_404(self.kwargs['task_id'])
            organization = resource.project.organization

        membership = require_member(organization, self.request.user)
        if self.resource_kind == 'project':
            require_project_access(resource, membership)
        else:
            require_task_access(resource, membership)
        ctx = (resource, organization, membership)
        self._resource_ctx = ctx
        return ctx

    def get_attachment_model(self):
        if self.resource_kind == 'project':
            return ProjectAttachment
        return TaskAttachment

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return AttachmentCreateSerializer
        if self.resource_kind == 'project':
            return ProjectAttachmentSerializer
        return TaskAttachmentSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        resource, organization, _ = self.get_resource_context()
        context.update({
            'resource': resource,
            'organization': organization,
            'resource_field': self.resource_kind,
            'attachment_model': self.get_attachment_model(),
        })
        return context

    def get_queryset(self):
        resource, _, _ = self.get_resource_context()
        return self.get_attachment_model().objects.filter(
            **{self.resource_kind: resource},
            file__deleted_at__isnull=True,
        ).select_related(
            'file',
            'file__organization',
            'file__uploaded_by',
            'added_by',
        )

    @enforce_csrf
    def post(self, request, *args, **kwargs):
        resource, _, membership = self.get_resource_context()
        if self.resource_kind == 'project':
            require_project_management(membership, resource)
        else:
            require_task_management(resource, membership)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        attachment = serializer.save()
        resource = self.get_resource_context()[0]
        record_activity(
            organization=resource.organization
            if self.resource_kind == 'project'
            else resource.project.organization,
            actor=request.user,
            action='attachment_added',
            target_type=f'{self.resource_kind}_attachment',
            target_id=attachment.id,
            project=resource if self.resource_kind == 'project' else resource.project,
            task=resource if self.resource_kind == 'task' else None,
            changes={'file_id': str(attachment.file_id)},
        )
        response_serializer = (
            ProjectAttachmentSerializer
            if self.resource_kind == 'project'
            else TaskAttachmentSerializer
        )
        return Response(
            response_serializer(
                attachment,
                context={'request': request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class ProjectAttachmentListCreateView(ResourceAttachmentListCreateView):
    resource_kind = 'project'


class TaskAttachmentListCreateView(ResourceAttachmentListCreateView):
    resource_kind = 'task'


class ResourceAttachmentDetailView(APIView):
    permission_classes = [IsAuthenticated]
    resource_kind = None

    def delete(self, request, attachment_id, **kwargs):
        if self.resource_kind == 'project':
            resource = get_project_or_404(kwargs['project_id'])
            organization = resource.organization
        else:
            resource = get_task_or_404(kwargs['task_id'])
            organization = resource.project.organization
        membership = require_member(organization, request.user)
        if self.resource_kind == 'project':
            require_project_access(resource, membership)
            require_project_management(membership, resource)
            attachment = get_object_or_404(
                ProjectAttachment,
                project=resource,
                pk=attachment_id,
            )
        else:
            require_task_access(resource, membership)
            require_task_management(resource, membership)
            attachment = get_object_or_404(
                TaskAttachment,
                task=resource,
                pk=attachment_id,
            )
        record_activity(
            organization=organization,
            actor=request.user,
            action='attachment_removed',
            target_type=f'{self.resource_kind}_attachment',
            target_id=attachment.id,
            project=resource if self.resource_kind == 'project' else resource.project,
            task=resource if self.resource_kind == 'task' else None,
            changes={'file_id': str(attachment.file_id)},
        )
        attachment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjectAttachmentDetailView(ResourceAttachmentDetailView):
    resource_kind = 'project'

    @enforce_csrf
    def delete(self, request, project_id, attachment_id):
        return super().delete(
            request,
            attachment_id,
            project_id=project_id,
        )


class TaskAttachmentDetailView(ResourceAttachmentDetailView):
    resource_kind = 'task'

    @enforce_csrf
    def delete(self, request, task_id, attachment_id):
        return super().delete(
            request,
            attachment_id,
            task_id=task_id,
        )


class CommentAttachmentListCreateView(ListAPIView):
    permission_classes = [IsAuthenticated]

    def get_comment(self):
        cached = getattr(self, '_comment_ctx', None)
        if cached is not None:
            return cached
        comment = get_comment_or_404(self.kwargs['comment_id'])
        membership = require_comment_access(comment, self.request.user)
        ctx = (comment, membership)
        self._comment_ctx = ctx
        return ctx

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CommentAttachmentCreateSerializer
        return CommentAttachmentSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        comment, _ = self.get_comment()
        context['comment'] = comment
        return context

    def get_queryset(self):
        comment, _ = self.get_comment()
        return CommentAttachment.objects.filter(
            content_type=ContentType.objects.get_for_model(Comment),
            object_id=comment.id,
            file__deleted_at__isnull=True,
        ).select_related(
            'file',
            'file__organization',
            'file__uploaded_by',
            'added_by',
        )

    @enforce_csrf
    def post(self, request, *args, **kwargs):
        comment, membership = self.get_comment()
        require_comment_management(comment, request.user, membership)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        attachment = serializer.save()
        record_activity(
            organization=comment.project.organization,
            actor=request.user,
            action='attachment_added',
            target_type='comment_attachment',
            target_id=attachment.id,
            project=comment.project,
            task=comment.task,
            changes={'comment_id': str(comment.id), 'file_id': str(attachment.file_id)},
        )
        return Response(
            CommentAttachmentSerializer(
                attachment,
                context={'request': request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class CommentAttachmentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @enforce_csrf
    def delete(self, request, comment_id, attachment_id):
        comment = get_comment_or_404(comment_id)
        membership = require_comment_access(comment, request.user)
        require_comment_management(comment, request.user, membership)
        attachment = get_object_or_404(
            CommentAttachment,
            content_type=ContentType.objects.get_for_model(Comment),
            object_id=comment.id,
            pk=attachment_id,
        )
        record_activity(
            organization=comment.project.organization,
            actor=request.user,
            action='attachment_removed',
            target_type='comment_attachment',
            target_id=attachment.id,
            project=comment.project,
            task=comment.task,
            changes={'comment_id': str(comment.id), 'file_id': str(attachment.file_id)},
        )
        attachment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
