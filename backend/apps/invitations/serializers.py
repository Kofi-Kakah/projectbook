from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from apps.organizations.models import OrganizationMember

from .models import OrganizationInvitation
from .services import (
    create_invitation_token,
    hash_invitation_token,
    invitation_expiry,
    send_invitation_email,
)

User = get_user_model()


class OrganizationInvitationSerializer(serializers.ModelSerializer):
    invited_by = serializers.UUIDField(source='invited_by_id', read_only=True)

    class Meta:
        model = OrganizationInvitation
        fields = (
            'id',
            'organization',
            'invited_by',
            'email',
            'role',
            'status',
            'expires_at',
            'accepted_at',
            'rejected_at',
            'revoked_at',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields


class OrganizationInvitationCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.ChoiceField(
        choices=[
            ('admin', 'Admin'),
            ('project_manager', 'Project Manager'),
            ('member', 'Member'),
            ('guest', 'Guest'),
        ],
        default='member',
    )

    def validate_email(self, value):
        email = User.objects.normalize_email(value)
        organization = self.context['organization']

        if OrganizationMember.objects.filter(
            organization=organization,
            user__email__iexact=email,
        ).exists():
            raise serializers.ValidationError(
                'This user is already an organization member.'
            )

        if OrganizationInvitation.objects.filter(
            organization=organization,
            email__iexact=email,
            status=OrganizationInvitation.Status.PENDING,
        ).exists():
            raise serializers.ValidationError(
                'A pending invitation already exists for this email.'
            )

        return email

    def create(self, validated_data):
        token = create_invitation_token()
        with transaction.atomic():
            invitation = OrganizationInvitation.objects.create(
                organization=self.context['organization'],
                invited_by=self.context['request'].user,
                email=validated_data['email'],
                role=validated_data['role'],
                token_hash=hash_invitation_token(token),
                expires_at=invitation_expiry(),
            )
            send_invitation_email(invitation, token)
        return invitation


class InvitationTokenSerializer(serializers.Serializer):
    token = serializers.CharField(write_only=True)

    def validate(self, attrs):
        token_hash = hash_invitation_token(attrs['token'])
        try:
            invitation = OrganizationInvitation.objects.select_related(
                'organization',
                'invited_by',
            ).get(token_hash=token_hash)
        except OrganizationInvitation.DoesNotExist:
            raise serializers.ValidationError({
                'token': 'The invitation is invalid.',
            }) from None

        if invitation.status != OrganizationInvitation.Status.PENDING:
            raise serializers.ValidationError({
                'token': 'The invitation is no longer pending.',
            })
        if invitation.expires_at <= timezone.now():
            raise serializers.ValidationError({
                'token': 'The invitation has expired.',
            })

        user = self.context['request'].user
        if user.email.casefold() != invitation.email.casefold():
            raise serializers.ValidationError({
                'token': 'This invitation belongs to a different email.',
            })

        attrs['invitation'] = invitation
        return attrs


class InvitationAcceptSerializer(InvitationTokenSerializer):
    def create(self, validated_data):
        invitation = validated_data['invitation']
        user = self.context['request'].user
        with transaction.atomic():
            membership, created = OrganizationMember.objects.get_or_create(
                organization=invitation.organization,
                user=user,
                defaults={'role': invitation.role},
            )
            if not created and membership.role != invitation.role:
                membership.role = invitation.role
                membership.save(update_fields=['role', 'updated_at'])

            invitation.status = OrganizationInvitation.Status.ACCEPTED
            invitation.accepted_at = timezone.now()
            invitation.save(update_fields=[
                'status',
                'accepted_at',
                'updated_at',
            ])
        return invitation


class InvitationRejectSerializer(InvitationTokenSerializer):
    def create(self, validated_data):
        invitation = validated_data['invitation']
        invitation.status = OrganizationInvitation.Status.REJECTED
        invitation.rejected_at = timezone.now()
        invitation.save(update_fields=[
            'status',
            'rejected_at',
            'updated_at',
        ])
        return invitation
