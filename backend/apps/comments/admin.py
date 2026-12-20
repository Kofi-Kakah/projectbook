from django.contrib import admin

from .models import Comment, CommentMention


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'project', 'task', 'author', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('body', 'author__email', 'project__name', 'task__key')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(CommentMention)
class CommentMentionAdmin(admin.ModelAdmin):
    list_display = ('comment', 'user', 'created_at')
    search_fields = ('user__email', 'comment__body')
    readonly_fields = ('id', 'created_at', 'updated_at')
