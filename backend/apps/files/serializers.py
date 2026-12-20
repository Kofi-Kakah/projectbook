import logging

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from apps.comments.models import Comment
from apps.organizations.models import Organization
from apps.organizations.permissions import require_member

from .models import (
    CommentAttachment,
    ProjectAttachment,
    StoredFile,
    TaskAttachment,
)
from .storage import get_private_storage, store_uploaded_file
from .validators import validate_upload

logger = logging.getLogger(__name__)


class FileUploadSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    file = serializers.FileField(write_only=True)
    display_filename = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
    )

    def validate(self, attrs):
        organization = Organization.objects.filter(
            pk=attrs['organization_id'],
        ).first()
        if organization is None:
            raise serializers.ValidationError({
                'organization_id': 'Organization was not found.',
            })
        require_member(organization, self.context['request'].user)
        attrs['organization'] = organization

        try:
            metadata = validate_upload(attrs['file'])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({
                'file': exc.messages,
            }) from exc
        attrs['metadata'] = metadata

        display_filename = attrs.get('display_filename', '').strip()
        if not display_filename:
            display_filename = metadata.original_filename
        if any(ord(character) < 32 for character in display_filename):
            raise serializers.ValidationError({
                'display_filename': 'Filename contains invalid characters.',
            })
        attrs['display_filename'] = display_filename
        return attrs

    def create(self, validated_data):
        organization = validated_data['organization']
        uploaded_file = validated_data['file']
        stored = store_uploaded_file(uploaded_file, organization.id)
        try:
            with transaction.atomic():
                return StoredFile.objects.create(
                    organization=organization,
                    uploaded_by=self.context['request'].user,
                    original_filename=stored.metadata.original_filename,
                    display_filename=validated_data['display_filename'],
                    storage_key=stored.storage_key,
                    file_size=stored.metadata.file_size,
                    mime_type=stored.metadata.mime_type,
                    extension=stored.metadata.extension,
                )
        except Exception:
            try:
                get_private_storage().delete(stored.storage_key)
            except Exception:
                logger.exception(
                    'Failed to clean up stored upload %s after database error.',
                    stored.storage_key,
                )
            raise


class StoredFileMetadataSerializer(serializers.ModelSerializer):
    organization = serializers.UUIDField(source='organization_id', read_only=True)
    uploaded_by = serializers.UUIDField(source='uploaded_by_id', read_only=True)

    class Meta:
        model = StoredFile
        fields = (
            'id',
            'organization',
            'uploaded_by',
            'original_filename',
            'display_filename',
            'file_size',
            'mime_type',
            'extension',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields


class FileListQuerySerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    search = serializers.CharField(required=False, allow_blank=True)
    mime_type = serializers.CharField(required=False, allow_blank=True)
    extension = serializers.CharField(required=False, allow_blank=True)
    uploaded_by = serializers.UUIDField(required=False)
    ordering = serializers.ChoiceField(
        choices=(
            'created_at',
            '-created_at',
            'display_filename',
            '-display_filename',
            'file_size',
            '-file_size',
        ),
        required=False,
        default='-created_at',
    )


class StoredFileRenameSerializer(serializers.Serializer):
    display_filename = serializers.CharField(
        max_length=255,
        trim_whitespace=True,
    )

    def validate_display_filename(self, value):
        if any(ord(character) < 32 for character in value):
            raise serializers.ValidationError(
                'Filename contains invalid characters.'
            )
        return value


class AttachmentCreateSerializer(serializers.Serializer):
    file_id = serializers.UUIDField()

    def validate_file_id(self, value):
        resource = self.context['resource']
        resource_field = self.context['resource_field']
        attachment_model = self.context['attachment_model']
        stored_file = StoredFile.objects.filter(
            pk=value,
            organization=self.context['organization'],
            deleted_at__isnull=True,
        ).first()
        if stored_file is None:
            raise serializers.ValidationError(
                'File is not available in this organization.'
            )
        if attachment_model.objects.filter(
            file=stored_file,
            **{resource_field: resource},
        ).exists():
            raise serializers.ValidationError(
                'This file is already attached to the resource.'
            )
        self._file = stored_file
        return value

    def create(self, validated_data):
        return self.context['attachment_model'].objects.create(
            **{self.context['resource_field']: self.context['resource']},
            file=self._file,
            added_by=self.context['request'].user,
        )


class ProjectAttachmentSerializer(serializers.ModelSerializer):
    project = serializers.UUIDField(source='project_id', read_only=True)
    file = StoredFileMetadataSerializer(read_only=True)
    added_by = serializers.UUIDField(source='added_by_id', read_only=True)

    class Meta:
        model = ProjectAttachment
        fields = ('id', 'project', 'file', 'added_by', 'created_at', 'updated_at')
        read_only_fields = fields


class TaskAttachmentSerializer(serializers.ModelSerializer):
    task = serializers.UUIDField(source='task_id', read_only=True)
    file = StoredFileMetadataSerializer(read_only=True)
    added_by = serializers.UUIDField(source='added_by_id', read_only=True)

    class Meta:
        model = TaskAttachment
        fields = ('id', 'task', 'file', 'added_by', 'created_at', 'updated_at')
        read_only_fields = fields


class CommentAttachmentCreateSerializer(serializers.Serializer):
    file_id = serializers.UUIDField()

    def validate_file_id(self, value):
        comment = self.context['comment']
        stored_file = StoredFile.objects.filter(
            pk=value,
            organization=comment.project.organization,
            deleted_at__isnull=True,
        ).first()
        if stored_file is None:
            raise serializers.ValidationError(
                'File is not available in this organization.'
            )
        content_type = ContentType.objects.get_for_model(Comment)
        if CommentAttachment.objects.filter(
            content_type=content_type,
            object_id=comment.id,
            file=stored_file,
        ).exists():
            raise serializers.ValidationError(
                'This file is already attached to the comment.'
            )
        self._file = stored_file
        return value

    def create(self, validated_data):
        comment = self.context['comment']
        return CommentAttachment.objects.create(
            content_type=ContentType.objects.get_for_model(Comment),
            object_id=comment.id,
            file=self._file,
            added_by=self.context['request'].user,
        )


class CommentAttachmentSerializer(serializers.ModelSerializer):
    comment = serializers.UUIDField(source='object_id', read_only=True)
    file = StoredFileMetadataSerializer(read_only=True)
    added_by = serializers.UUIDField(source='added_by_id', read_only=True)

    class Meta:
        model = CommentAttachment
        fields = ('id', 'comment', 'file', 'added_by', 'created_at', 'updated_at')
        read_only_fields = fields

