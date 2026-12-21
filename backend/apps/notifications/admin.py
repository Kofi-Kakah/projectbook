from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'recipient',
        'organization',
        'event_type',
        'read_at',
        'created_at',
    )
    list_filter = ('event_type', 'read_at', 'created_at')
    search_fields = ('title', 'message', 'recipient__email', 'organization__name')
    readonly_fields = ('id', 'created_at', 'updated_at')
