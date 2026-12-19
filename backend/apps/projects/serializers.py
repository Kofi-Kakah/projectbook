from datetime import date
from uuid import UUID

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils.text import slugify
from rest_framework import serializers

from apps.organizations.models import OrganizationMember
from apps.organizations.permissions import (
    get_organization_or_404,
    require_member,
)

from .models import Project, ProjectActivity, ProjectMember
from .permissions import require_project_management

User = get_user_model()


class ProjectActivitySerializer(serializers.ModelSerializer):
    actor = serializers.UUIDField(source='actor_id', read_only=True)

    class Meta:
        model = ProjectActivity
        fields = (
            'id',
            'actor',
            'action',
            'changes',
            'created_at',
        )
        read_only_fields = fields


class ProjectSerializer(serializers.ModelSerializer):
    organization_id = serializers.UUIDField(write_only=True)
    organization = serializers.UUIDField(
        source='organization_id',
        read_only=True,
    )
    project_manager = serializers.UUIDField(
        source='project_manager_id',
        read_only=True,
    )
    project_manager_id = serializers.UUIDField(
        write_only=True,
        required=False,
        allow_null=True,
    )
    created_by = serializers.UUIDField(
        source='created_by_id',
        read_only=True,
    )
    key = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=20,
    )
    progress_percentage = serializers.IntegerField(
        min_value=0,
        max_value=100,
        required=False,
    )

    class Meta:
        model = Project
        fields = (
            'id',
            'organization',
            'organization_id',
            'name',
            'key',
            'description',
            'status',
            'priority',
            'start_date',
            'deadline',
            'project_manager',
            'project_manager_id',
            'created_by',
            'progress_percentage',
            'archived_at',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'organization',
            'project_manager',
            'created_by',
            'archived_at',
            'created_at',
            'updated_at',
        )

    def validate(self, attrs):
        start_date = attrs.get(
            'start_date',
            getattr(self.instance, 'start_date', None),
        )
        deadline = attrs.get(
            'deadline',
            getattr(self.instance, 'deadline', None),
        )
        if start_date and deadline and deadline < start_date:
            raise serializers.ValidationError({
                'deadline': 'Deadline cannot be before the start date.',
            })

        status = attrs.get(
            'status',
            getattr(self.instance, 'status', None),
        )
        if status == Project.Status.COMPLETED:
            attrs['progress_percentage'] = 100
        elif status in {
            Project.Status.PLANNING,
            Project.Status.CANCELLED,
        }:
            attrs['progress_percentage'] = 0

        manager_id = attrs.pop('project_manager_id', serializers.empty)
        if manager_id is not serializers.empty:
            if manager_id is None:
                attrs['project_manager'] = None
            else:
                organization = (
                    self.context.get('organization')
                    or getattr(self.instance, 'organization', None)
                )
                if organization is None:
                    raise serializers.ValidationError({
                        'project_manager_id': (
                            'Organization context is required.'
                        ),
                    })
                user = User.objects.filter(
                    pk=manager_id,
                    is_active=True,
                ).first()
                if not user:
                    raise serializers.ValidationError({
                        'project_manager_id': 'User does not exist.',
                    })
                if not OrganizationMember.objects.filter(
                    organization=organization,
                    user=user,
                ).exists():
                    raise serializers.ValidationError({
                        'project_manager_id': (
                            'Project manager must be an organization member.'
                        ),
                    })
                attrs['project_manager'] = user

        return attrs

    def validate_organization_id(self, value):
        organization = get_organization_or_404(value)
        membership = require_member(
            organization,
            self.context['request'].user,
        )
        require_project_management(membership)
        self.context['organization'] = organization
        return value

    def validate_key(self, value):
        if not value:
            return value
        key = value.upper()
        if not key.replace('-', '').replace('_', '').isalnum():
            raise serializers.ValidationError(
                'Project key can contain letters, numbers, hyphens, '
                'and underscores.'
            )
        return key

    def create(self, validated_data):
        organization_id = validated_data.pop('organization_id')
        organization = get_organization_or_404(organization_id)

        key = validated_data.pop('key', None)
        if key:
            key = key.upper()
        else:
            base_key = slugify(validated_data['name']).replace('-', '')[:20]
            key = base_key.upper() or 'PROJECT'

        candidate = key
        suffix = 2
        while Project.objects.filter(
            organization=organization,
            key=candidate,
        ).exists():
            candidate = f'{key}-{suffix}'
            suffix += 1

        project = Project.objects.create(
            **validated_data,
            organization=organization,
            key=candidate,
            created_by=self.context['request'].user,
        )
        if project.project_manager:
            ProjectMember.objects.create(
                project=project,
                user=project.project_manager,
                role=ProjectMember.Role.PROJECT_MANAGER,
            )
        ProjectActivity.objects.create(
            project=project,
            actor=self.context['request'].user,
            action='created',
            changes={'name': project.name},
        )
        return project

    def update(self, instance, validated_data):
        old_project_manager_id = instance.project_manager_id
        old_values = {
            field: getattr(instance, field)
            for field in (
                'name',
                'description',
                'status',
                'priority',
                'start_date',
                'deadline',
                'progress_percentage',
                'project_manager_id',
            )
        }
        with transaction.atomic():
            project = super().update(instance, validated_data)
            if (
                old_project_manager_id
                and old_project_manager_id != project.project_manager_id
            ):
                ProjectMember.objects.filter(
                    project=project,
                    user_id=old_project_manager_id,
                    role=ProjectMember.Role.PROJECT_MANAGER,
                ).update(role=ProjectMember.Role.MEMBER)
            if project.project_manager:
                ProjectMember.objects.update_or_create(
                    project=project,
                    user=project.project_manager,
                    defaults={'role': ProjectMember.Role.PROJECT_MANAGER},
                )
            changes = {
                field: {
                    'from': (
                        old_values[field].isoformat()
                        if isinstance(old_values[field], date)
                        else str(old_values[field])
                        if isinstance(old_values[field], UUID)
                        else old_values[field]
                    ),
                    'to': (
                        getattr(project, field).isoformat()
                        if isinstance(getattr(project, field), date)
                        else str(getattr(project, field))
                        if isinstance(getattr(project, field), UUID)
                        else getattr(project, field)
                    ),
                }
                for field in old_values
                if old_values[field] != (
                    getattr(project, field)
                    if field != 'project_manager_id'
                    else project.project_manager_id
                )
            }
            if changes:
                ProjectActivity.objects.create(
                    project=project,
                    actor=self.context['request'].user,
                    action='updated',
                    changes=changes,
                )
        return project
