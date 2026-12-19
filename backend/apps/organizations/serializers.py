from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils.text import slugify
from rest_framework import serializers

from .models import Organization, OrganizationMember

User = get_user_model()


class OrganizationSerializer(serializers.ModelSerializer):
    owner = serializers.PrimaryKeyRelatedField(read_only=True)
    logo_url = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = (
            'id',
            'name',
            'slug',
            'description',
            'website',
            'timezone',
            'logo_url',
            'owner',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'slug',
            'logo_url',
            'owner',
            'created_at',
            'updated_at',
        )

    def get_logo_url(self, obj):
        if not obj.logo:
            return None
        request = self.context.get('request')
        url = obj.logo.url
        return request.build_absolute_uri(url) if request else url

    def create(self, validated_data):
        base_slug = slugify(validated_data['name'])
        if not base_slug:
            base_slug = 'organization'

        slug = base_slug
        suffix = 2
        while Organization.objects.filter(slug=slug).exists():
            slug = f'{base_slug}-{suffix}'
            suffix += 1

        with transaction.atomic():
            organization = Organization.objects.create(
                **validated_data,
                slug=slug,
                owner=self.context['request'].user,
            )
            OrganizationMember.objects.create(
                organization=organization,
                user=self.context['request'].user,
                role=OrganizationMember.Role.OWNER,
            )
        return organization


class OrganizationSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ('name', 'description', 'website', 'timezone')

    def validate_timezone(self, value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise serializers.ValidationError(
                'Use a valid IANA timezone, such as UTC or America/New_York.'
            ) from None
        return value


class OrganizationLogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ('logo',)

    def validate_logo(self, value):
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                'Organization logos must be 5 MB or smaller.'
            )
        if value.content_type not in {
            'image/jpeg',
            'image/png',
            'image/webp',
        }:
            raise serializers.ValidationError(
                'Use a JPEG, PNG, or WEBP image.'
            )
        return value

    def update(self, instance, validated_data):
        old_logo = instance.logo
        instance = super().update(instance, validated_data)
        if old_logo and old_logo.name != instance.logo.name:
            old_logo.delete(save=False)
        return instance


class OrganizationMemberSerializer(serializers.ModelSerializer):
    user = serializers.UUIDField(source='user_id', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = OrganizationMember
        fields = (
            'id',
            'organization',
            'user',
            'user_email',
            'username',
            'role',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields


class OrganizationMemberCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.ChoiceField(
        choices=[
            OrganizationMember.Role.ADMIN,
            OrganizationMember.Role.PROJECT_MANAGER,
            OrganizationMember.Role.MEMBER,
            OrganizationMember.Role.GUEST,
        ],
        default=OrganizationMember.Role.MEMBER,
    )

    def validate_email(self, value):
        email = User.objects.normalize_email(value)
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if not user:
            raise serializers.ValidationError(
                'No active user exists with this email.'
            )
        organization = self.context['organization']
        if OrganizationMember.objects.filter(
            organization=organization,
            user=user,
        ).exists():
            raise serializers.ValidationError(
                'This user is already an organization member.'
            )
        self._user = user
        return email

    def create(self, validated_data):
        return OrganizationMember.objects.create(
            organization=self.context['organization'],
            user=self._user,
            role=validated_data['role'],
        )


class OrganizationMemberUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrganizationMember
        fields = ('role',)


class OrganizationOwnershipTransferSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
