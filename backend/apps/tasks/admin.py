from django.contrib import admin

from .models import Task, TaskActivity


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        'key',
        'title',
        'project',
        'status',
        'priority',
        'due_date',
        'deleted_at',
    )
    list_filter = ('status', 'priority', 'deleted_at')
    search_fields = ('key', 'title', 'project__name')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(TaskActivity)
class TaskActivityAdmin(admin.ModelAdmin):
    list_display = ('task', 'actor', 'action', 'created_at')
    list_filter = ('action',)
    readonly_fields = ('id', 'created_at', 'updated_at')
