from django.contrib import admin

from .models import OrganizationInvitation


@admin.register(OrganizationInvitation)
class OrganizationInvitationAdmin(admin.ModelAdmin):
    list_display = (
        'email',
        'organization',
        'role',
        'status',
        'expires_at',
    )
    list_filter = ('status', 'role')
    search_fields = ('email', 'organization__name')
    readonly_fields = (
        'id',
        'token_hash',
        'created_at',
        'updated_at',
    )
