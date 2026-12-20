from rest_framework import serializers

from .models import Activity


class ActivitySerializer(serializers.ModelSerializer):
    actor = serializers.UUIDField(source='actor_id', read_only=True)
    actor_username = serializers.CharField(
        source='actor.username',
        read_only=True,
        allow_null=True,
    )
    organization = serializers.UUIDField(
        source='organization_id',
        read_only=True,
    )
    project = serializers.UUIDField(
        source='project_id',
        read_only=True,
        allow_null=True,
    )
    task = serializers.UUIDField(
        source='task_id',
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Activity
        fields = (
            'id',
            'organization',
            'project',
            'task',
            'actor',
            'actor_username',
            'action',
            'target_type',
            'target_id',
            'changes',
            'created_at',
        )
        read_only_fields = fields
