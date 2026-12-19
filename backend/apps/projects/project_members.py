from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import ProjectMember

User = get_user_model()


class ProjectMemberSerializer(serializers.ModelSerializer):
    user = serializers.UUIDField(source='user_id', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = ProjectMember
        fields = (
            'id',
            'project',
            'user',
            'user_email',
            'username',
            'role',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields


class ProjectMemberCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.ChoiceField(
        choices=[
            ProjectMember.Role.PROJECT_MANAGER,
            ProjectMember.Role.MEMBER,
            ProjectMember.Role.GUEST,
        ],
        default=ProjectMember.Role.MEMBER,
    )

    def validate_email(self, value):
        email = User.objects.normalize_email(value)
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if not user:
            raise serializers.ValidationError(
                'No active user exists with this email.'
            )
        project = self.context['project']
        if not project.organization.members.filter(user=user).exists():
            raise serializers.ValidationError(
                'Project members must belong to the organization.'
            )
        if ProjectMember.objects.filter(project=project, user=user).exists():
            raise serializers.ValidationError(
                'This user is already a project member.'
            )
        self._user = user
        return email

    def create(self, validated_data):
        return ProjectMember.objects.create(
            project=self.context['project'],
            user=self._user,
            role=validated_data['role'],
        )


class ProjectMemberUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectMember
        fields = ('role',)
