from datetime import date

from django.db import transaction
from rest_framework import serializers

from apps.organizations.permissions import require_member
from apps.projects.permissions import (
    get_project_or_404,
    require_project_access,
    require_project_management,
)

from .models import Task, TaskActivity


class TaskActivitySerializer(serializers.ModelSerializer):
    actor = serializers.UUIDField(source='actor_id', read_only=True)

    class Meta:
        model = TaskActivity
        fields = (
            'id',
            'actor',
            'action',
            'changes',
            'created_at',
        )
        read_only_fields = fields


class TaskSerializer(serializers.ModelSerializer):
    project_id = serializers.UUIDField(write_only=True)
    project = serializers.UUIDField(
        source='project_id',
        read_only=True,
    )
    created_by = serializers.UUIDField(
        source='created_by_id',
        read_only=True,
    )
    labels = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
    )

    class Meta:
        model = Task
        fields = (
            'id',
            'project',
            'project_id',
            'title',
            'key',
            'description',
            'status',
            'priority',
            'start_date',
            'due_date',
            'labels',
            'created_by',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'project',
            'key',
            'created_by',
            'created_at',
            'updated_at',
        )

    def validate(self, attrs):
        start_date = attrs.get(
            'start_date',
            getattr(self.instance, 'start_date', None),
        )
        due_date = attrs.get(
            'due_date',
            getattr(self.instance, 'due_date', None),
        )
        if start_date and due_date and due_date < start_date:
            raise serializers.ValidationError({
                'due_date': 'Due date cannot be before the start date.',
            })

        labels = attrs.get(
            'labels',
            getattr(self.instance, 'labels', []),
        )
        attrs['labels'] = sorted(set(labels))
        return attrs

    def validate_project_id(self, value):
        project = get_project_or_404(value)
        membership = require_member(
            project.organization,
            self.context['request'].user,
        )
        require_project_access(project, membership)
        require_project_management(membership, project)
        self.context['project'] = project
        return value

    def create(self, validated_data):
        project_id = validated_data.pop('project_id')
        project = get_project_or_404(project_id)
        prefix = project.key[:20]
        sequence = 1
        while Task.objects.filter(
            project=project,
            key=f'{prefix}-{sequence}',
        ).exists():
            sequence += 1

        task = Task.objects.create(
            **validated_data,
            project=project,
            key=f'{prefix}-{sequence}',
            created_by=self.context['request'].user,
        )
        TaskActivity.objects.create(
            task=task,
            actor=self.context['request'].user,
            action='created',
            changes={'title': task.title},
        )
        return task

    def update(self, instance, validated_data):
        old_values = {
            field: getattr(instance, field)
            for field in (
                'title',
                'description',
                'status',
                'priority',
                'start_date',
                'due_date',
                'labels',
            )
        }
        with transaction.atomic():
            task = super().update(instance, validated_data)
            changes = {
                field: {
                    'from': (
                        old_values[field].isoformat()
                        if isinstance(old_values[field], date)
                        else old_values[field]
                    ),
                    'to': (
                        getattr(task, field).isoformat()
                        if isinstance(getattr(task, field), date)
                        else getattr(task, field)
                    ),
                }
                for field in old_values
                if old_values[field] != getattr(task, field)
            }
            if changes:
                TaskActivity.objects.create(
                    task=task,
                    actor=self.context['request'].user,
                    action='updated',
                    changes=changes,
                )
        return task
