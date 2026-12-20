from django.contrib import admin

from .models import Activity


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = (
        'action',
        'target_type',
        'organization',
        'project',
        'task',
        'actor',
        'created_at',
    )
    list_filter = ('action', 'target_type', 'created_at')
    search_fields = (
        'target_id',
        'actor__email',
        'organization__name',
        'project__name',
        'task__key',
    )
    readonly_fields = ('id', 'created_at', 'updated_at')
