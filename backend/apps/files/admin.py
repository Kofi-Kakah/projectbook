from django.contrib import admin

from .models import (
    CommentAttachment,
    ProjectAttachment,
    StoredFile,
    TaskAttachment,
)


@admin.register(StoredFile)
class StoredFileAdmin(admin.ModelAdmin):
    list_display = (
        'display_filename',
        'organization',
        'uploaded_by',
        'file_size',
        'deleted_at',
        'created_at',
    )
    list_filter = ('organization', 'deleted_at', 'mime_type')
    search_fields = (
        'original_filename',
        'display_filename',
        'storage_key',
    )
    readonly_fields = ('id', 'created_at', 'updated_at')


admin.site.register(ProjectAttachment)
admin.site.register(TaskAttachment)
admin.site.register(CommentAttachment)
