from datetime import date

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from apps.notifications.services import (
    create_notification,
    notify_task_status_changed,
)
from apps.organizations.models import OrganizationMember
from apps.organizations.permissions import require_member
from apps.projects.permissions import (
    get_project_or_404,
    require_project_access,
    require_project_management,
)

from .models import Task, TaskActivity, TaskAssignee, TaskDependency

User = get_user_model()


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


class TaskAssigneeSerializer(serializers.ModelSerializer):
    user = serializers.UUIDField(source='user_id', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    assigned_by = serializers.UUIDField(
        source='assigned_by_id',
        read_only=True,
    )

    class Meta:
        model = TaskAssignee
        fields = (
            'id',
            'task',
            'user',
            'user_email',
            'username',
            'assigned_by',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields


class TaskAssigneeCreateSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()

    def validate_user_id(self, value):
        task = self.context['task']
        user = User.objects.filter(pk=value, is_active=True).first()
        if not user:
            raise serializers.ValidationError('User does not exist.')
        if not task.project.members.filter(user=user).exists():
            raise serializers.ValidationError(
                'Task assignees must be project members.'
            )
        if not OrganizationMember.objects.filter(
            organization=task.project.organization,
            user=user,
        ).exists():
            raise serializers.ValidationError(
                'Task assignees must belong to the project organization.'
            )
        if TaskAssignee.objects.filter(task=task, user=user).exists():
            raise serializers.ValidationError(
                'This user is already assigned to the task.'
            )
        self._user = user
        return value

    def create(self, validated_data):
        with transaction.atomic():
            assignee = TaskAssignee.objects.create(
                task=self.context['task'],
                user=self._user,
                assigned_by=self.context['request'].user,
            )
            TaskActivity.objects.create(
                task=self.context['task'],
                actor=self.context['request'].user,
                action='assignee_added',
                changes={'user_id': str(assignee.user_id)},
            )
            create_notification(
                organization=self.context['task'].project.organization,
                recipient=assignee.user,
                event_type='task_assigned',
                title='Task assigned to you',
                message=f'You were assigned to {self.context["task"].key}.',
                data={
                    'task_id': str(self.context['task'].id),
                    'project_id': str(self.context['task'].project_id),
                },
            )
        return assignee


class TaskDependencySerializer(serializers.ModelSerializer):
    task = serializers.UUIDField(source='task_id', read_only=True)
    depends_on = serializers.UUIDField(
        source='depends_on_id',
        read_only=True,
    )

    class Meta:
        model = TaskDependency
        fields = (
            'id',
            'task',
            'depends_on',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields


class TaskDependencyCreateSerializer(serializers.Serializer):
    depends_on_id = serializers.UUIDField()

    def validate_depends_on_id(self, value):
        task = self.context['task']
        depends_on = Task.objects.filter(
            pk=value,
            project=task.project,
            deleted_at__isnull=True,
        ).first()
        if not depends_on:
            raise serializers.ValidationError(
                'Dependency task does not exist in this project.'
            )
        if depends_on.pk == task.pk:
            raise serializers.ValidationError(
                'A task cannot depend on itself.'
            )
        if TaskDependency.objects.filter(
            task=task,
            depends_on=depends_on,
        ).exists():
            raise serializers.ValidationError(
                'This dependency already exists.'
            )
        if dependency_reaches(depends_on, task):
            raise serializers.ValidationError(
                'This dependency would create a cycle.'
            )
        self._depends_on = depends_on
        return value

    def create(self, validated_data):
        return TaskDependency.objects.create(
            task=self.context['task'],
            depends_on=self._depends_on,
        )


def dependency_reaches(start, target):
    stack = [start]
    visited = set()
    while stack:
        current = stack.pop()
        if current.pk == target.pk:
            return True
        if current.pk in visited:
            continue
        visited.add(current.pk)
        stack.extend(
            dependency.depends_on
            for dependency in current.dependencies.select_related(
                'depends_on'
            )
        )
    return False


class TaskSubtaskCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(
        required=False,
        allow_blank=True,
        default='',
    )
    priority = serializers.ChoiceField(
        choices=Task.Priority,
        default=Task.Priority.MEDIUM,
    )

    def create(self, validated_data):
        parent = self.context['task']
        prefix = parent.key[:20]
        sequence = 1
        while Task.objects.filter(
            project=parent.project,
            key=f'{prefix}-{sequence}',
        ).exists():
            sequence += 1
        with transaction.atomic():
            subtask = Task.objects.create(
                project=parent.project,
                parent_task=parent,
                title=validated_data['title'],
                description=validated_data['description'],
                priority=validated_data['priority'],
                key=f'{prefix}-{sequence}',
                position=Task.objects.filter(
                    project=parent.project,
                    status=Task.Status.TODO,
                    deleted_at__isnull=True,
                ).count(),
                created_by=self.context['request'].user,
            )
            TaskActivity.objects.create(
                task=subtask,
                actor=self.context['request'].user,
                action='created',
                changes={'title': subtask.title, 'parent': str(parent.id)},
            )
        return subtask


class TaskSerializer(serializers.ModelSerializer):
    project_id = serializers.UUIDField(write_only=True)
    project = serializers.UUIDField(
        source='project_id',
        read_only=True,
    )
    parent_task = serializers.UUIDField(
        source='parent_task_id',
        read_only=True,
        allow_null=True,
    )
    created_by = serializers.UUIDField(
        source='created_by_id',
        read_only=True,
    )
    labels = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
    )
    assignees = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = (
            'id',
            'project',
            'project_id',
            'parent_task',
            'title',
            'key',
            'description',
            'status',
            'position',
            'priority',
            'start_date',
            'due_date',
            'labels',
            'assignees',
            'created_by',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'project',
            'key',
            'position',
            'created_by',
            'created_at',
            'updated_at',
        )

    def get_assignees(self, obj):
        assignments = getattr(obj, '_prefetched_objects_cache', {}).get(
            'assignees'
        )
        if assignments is None:
            assignments = obj.assignees.select_related('user').all()
        return [
            {
                'user': str(assignment.user_id),
                'username': assignment.user.username,
            }
            for assignment in assignments
        ]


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
            position=Task.objects.filter(
                project=project,
                status=validated_data.get('status', Task.Status.TODO),
                deleted_at__isnull=True,
            ).count(),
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
        previous_status = instance.status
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
            if task.status != previous_status:
                last_position = Task.objects.filter(
                    project=task.project,
                    status=task.status,
                    deleted_at__isnull=True,
                ).exclude(pk=task.pk).order_by('-position').values_list(
                    'position', flat=True,
                ).first()
                task.position = (last_position + 1) if last_position is not None else 0
                task.save(update_fields=('position', 'updated_at'))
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
            notify_task_status_changed(
                task,
                self.context['request'].user,
                previous_status,
            )
        return task


class TaskMoveSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Task.Status)
    position = serializers.IntegerField(min_value=0)
