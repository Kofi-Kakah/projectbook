from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import enforce_csrf
from apps.organizations.models import Organization
from apps.organizations.permissions import require_member

from .models import StoredFile
from .permissions import require_file_management
from .serializers import (
    FileListQuerySerializer,
    FileUploadSerializer,
    StoredFileMetadataSerializer,
    StoredFileRenameSerializer,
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
        stored_file.display_filename = serializer.validated_data[
            'display_filename'
        ]
        stored_file.save(update_fields=('display_filename', 'updated_at'))
        return Response(StoredFileMetadataSerializer(stored_file).data)

    @enforce_csrf
    def delete(self, request, file_id):
        stored_file = get_authorized_file_record(file_id, request.user)
        membership = require_member(stored_file.organization, request.user)
        require_file_management(stored_file, request.user, membership)
        stored_file.deleted_at = timezone.now()
        stored_file.save(update_fields=('deleted_at', 'updated_at'))
        return Response(status=status.HTTP_204_NO_CONTENT)


class FileDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, file_id):
        stored_file, storage = get_authorized_file(file_id, request.user)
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
