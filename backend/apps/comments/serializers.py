from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from apps.notifications.services import create_notification
from apps.organizations.models import OrganizationMember
from apps.projects.models import ProjectMember
from apps.projects.permissions import require_project_access
from apps.tasks.models import TaskAssignee

from .models import Comment, CommentMention

User = get_user_model()


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.UUIDField(source='author_id', read_only=True)
    author_username = serializers.CharField(
        source='author.username',
        read_only=True,
    )
    mentions = serializers.SerializerMethodField()
    mention_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False,
        max_length=50,
    )

    class Meta:
        model = Comment
        fields = (
            'id',
            'project',
            'task',
            'author',
            'author_username',
            'body',
            'mentions',
            'mention_ids',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id', 'project', 'task', 'author', 'author_username',
            'mentions', 'created_at', 'updated_at',
        )

    def get_mentions(self, comment):
        return [str(mention.user_id) for mention in comment.mentions.all()]

    def validate_body(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Comment cannot be empty.')
        return value

    def validate_mention_ids(self, user_ids):
        if len(set(user_ids)) != len(user_ids):
            raise serializers.ValidationError('Mentioned users must be unique.')
        project = self.context['project']
        organization = project.organization
        memberships = OrganizationMember.objects.filter(
            organization=organization,
            user_id__in=user_ids,
        ).select_related('user')
        membership_by_user = {item.user_id: item for item in memberships}
        missing_ids = set(user_ids) - set(membership_by_user)
        if missing_ids:
            raise serializers.ValidationError(
                'Every mentioned user must belong to this organization.'
            )
        for membership in membership_by_user.values():
            require_project_access(project, membership)
        return user_ids

    @transaction.atomic
    def create(self, validated_data):
        mention_ids = validated_data.pop('mention_ids', [])
        comment = Comment.objects.create(
            project=self.context['project'],
            task=self.context.get('task'),
            author=self.context['request'].user,
            **validated_data,
        )
        CommentMention.objects.bulk_create([
            CommentMention(comment=comment, user_id=user_id)
            for user_id in mention_ids
        ])
        if comment.task_id:
            recipient_ids = TaskAssignee.objects.filter(
                task=comment.task,
                user__organization_memberships__organization=(
                    comment.project.organization
                ),
            ).exclude(
                user_id=comment.author_id,
            ).values_list('user_id', flat=True)
        else:
            recipient_ids = ProjectMember.objects.filter(
                project=comment.project,
                user__organization_memberships__organization=(
                    comment.project.organization
                ),
            ).exclude(
                user_id=comment.author_id,
            ).values_list('user_id', flat=True)
        for user_id in set(recipient_ids) - set(mention_ids):
            create_notification(
                organization=comment.project.organization,
                recipient_id=user_id,
                event_type='comment_created',
                title='New comment',
                message=(
                    f'{comment.author.username} commented on '
                    f'{comment.task.key if comment.task_id else comment.project.key}.'
                ),
                data={
                    'comment_id': str(comment.id),
                    'project_id': str(comment.project_id),
                    'task_id': str(comment.task_id) if comment.task_id else None,
                },
            )
        for user_id in mention_ids:
            create_notification(
                organization=comment.project.organization,
                recipient_id=user_id,
                event_type='comment_mention',
                title='You were mentioned',
                message=(
                    f'{comment.author.username} mentioned you in a '
                    f'{"task" if comment.task_id else "project"} comment.'
                ),
                data={
                    'comment_id': str(comment.id),
                    'project_id': str(comment.project_id),
                    'task_id': str(comment.task_id) if comment.task_id else None,
                },
            )
        return comment

    @transaction.atomic
    def update(self, instance, validated_data):
        mention_ids = validated_data.pop('mention_ids', None)
        instance = super().update(instance, validated_data)
        if mention_ids is not None:
            instance.mentions.exclude(user_id__in=mention_ids).delete()
            existing_ids = set(
                instance.mentions.values_list('user_id', flat=True)
            )
            CommentMention.objects.bulk_create([
                CommentMention(comment=instance, user_id=user_id)
                for user_id in mention_ids
                if user_id not in existing_ids
            ])
            for user_id in set(mention_ids) - existing_ids:
                create_notification(
                    organization=instance.project.organization,
                    recipient_id=user_id,
                    event_type='comment_mention',
                    title='You were mentioned',
                    message=(
                    f'{getattr(instance.author, "username", "Someone")} '
                    'mentioned you in a '
                        f'{"task" if instance.task_id else "project"} comment.'
                    ),
                    data={
                        'comment_id': str(instance.id),
                        'project_id': str(instance.project_id),
                        'task_id': (
                            str(instance.task_id) if instance.task_id else None
                        ),
                    },
                )
        return instance
