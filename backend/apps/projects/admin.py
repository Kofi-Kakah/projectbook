from django.contrib import admin

from .models import Project, ProjectActivity


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        'key',
        'name',
        'organization',
        'status',
        'priority',
        'deadline',
        'archived_at',
    )
    list_filter = ('status', 'priority', 'archived_at')
    search_fields = ('name', 'key', 'organization__name')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(ProjectActivity)
class ProjectActivityAdmin(admin.ModelAdmin):
    list_display = ('project', 'actor', 'action', 'created_at')
    list_filter = ('action',)
    readonly_fields = ('id', 'created_at', 'updated_at')
