from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import UUIDTimeStampedModel


class StoredFile(UUIDTimeStampedModel):
    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.CASCADE,
        related_name='stored_files',
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='uploaded_files',
        blank=True,
        null=True,
    )
    original_filename = models.CharField(max_length=255)
    display_filename = models.CharField(max_length=255)
    storage_key = models.CharField(max_length=512, unique=True)
    file_size = models.PositiveBigIntegerField(default=0)
    mime_type = models.CharField(max_length=255, blank=True)
    extension = models.CharField(max_length=20, blank=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        indexes = [
            models.Index(
                fields=('organization', 'deleted_at'),
                name='stored_file_org_del_idx',
            ),
            models.Index(
                fields=('organization', 'created_at'),
                name='stored_file_org_date_idx',
            ),
        ]
        ordering = ('-created_at',)

    def clean(self):
        super().clean()
        if self.organization_id and self.uploaded_by_id:
            is_member = self.organization.members.filter(
                user_id=self.uploaded_by_id,
            ).exists()
            if not is_member:
                raise ValidationError({
                    'uploaded_by': 'Uploader must belong to the organization.',
                })

    @property
    def is_deleted(self):
        return self.deleted_at is not None

    def __str__(self):
        return self.display_filename


class ProjectAttachment(UUIDTimeStampedModel):
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='file_attachments',
    )
    file = models.ForeignKey(
        StoredFile,
        on_delete=models.PROTECT,
        related_name='project_attachments',
    )
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='project_file_attachments_added',
        blank=True,
        null=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('project', 'file'),
                name='unique_project_file_attachment',
            ),
        ]
        indexes = [models.Index(fields=('project', 'created_at'))]
        ordering = ('-created_at',)

    def clean(self):
        super().clean()
        if (
            self.project_id
            and self.file_id
            and self.project.organization_id != self.file.organization_id
        ):
            raise ValidationError({
                'file': 'File and project must belong to the same organization.',
            })


class TaskAttachment(UUIDTimeStampedModel):
    task = models.ForeignKey(
        'tasks.Task',
        on_delete=models.CASCADE,
        related_name='file_attachments',
    )
    file = models.ForeignKey(
        StoredFile,
        on_delete=models.PROTECT,
        related_name='task_attachments',
    )
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='task_file_attachments_added',
        blank=True,
        null=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('task', 'file'),
                name='unique_task_file_attachment',
            ),
        ]
        indexes = [models.Index(fields=('task', 'created_at'))]
        ordering = ('-created_at',)

    def clean(self):
        super().clean()
        if (
            self.task_id
            and self.file_id
            and self.task.project.organization_id != self.file.organization_id
        ):
            raise ValidationError({
                'file': 'File and task must belong to the same organization.',
            })


class CommentAttachment(UUIDTimeStampedModel):
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        related_name='file_comment_attachments',
        limit_choices_to={'app_label': 'comments', 'model': 'comment'},
    )
    object_id = models.UUIDField()
    comment = GenericForeignKey('content_type', 'object_id')
    file = models.ForeignKey(
        StoredFile,
        on_delete=models.PROTECT,
        related_name='comment_attachments',
    )
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='comment_file_attachments_added',
        blank=True,
        null=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('content_type', 'object_id', 'file'),
                name='unique_comment_file_attachment',
            ),
        ]
        indexes = [models.Index(fields=('content_type', 'object_id'))]
        ordering = ('-created_at',)

    def clean(self):
        super().clean()
        if self.content_type_id and (
            self.content_type.app_label != 'comments'
            or self.content_type.model != 'comment'
        ):
            raise ValidationError({
                'content_type': 'Attachment target must be a comment.',
            })
