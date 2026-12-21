from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.generics import CreateAPIView, ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import enforce_csrf
from apps.activity.services import record_activity

from .models import Organization, OrganizationMember
from .permissions import (
    get_organization_or_404,
    require_management,
    require_member,
    require_removal,
    require_role_update,
    require_transfer,
)
from .serializers import (
    OrganizationLogoSerializer,
    OrganizationMemberCreateSerializer,
    OrganizationMemberSerializer,
    OrganizationMemberUpdateSerializer,
    OrganizationOwnershipTransferSerializer,
    OrganizationSerializer,
    OrganizationSettingsSerializer,
)


class OrganizationCreateView(CreateAPIView):
    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated]


class OrganizationListView(ListCreateAPIView):
    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Organization.objects.filter(
            members__user=self.request.user,
        ).select_related('owner').distinct()


class OrganizationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_context(self, organization_id):
        organization = get_organization_or_404(organization_id)
        actor = require_member(organization, self.request.user)
        return organization, actor

    def get(self, request, organization_id):
        organization, _ = self.get_context(organization_id)
        return Response(OrganizationSerializer(
            organization,
            context={'request': request},
        ).data)

    @enforce_csrf
    def patch(self, request, organization_id):
        organization, actor = self.get_context(organization_id)
        require_management(actor)
        serializer = OrganizationSettingsSerializer(
            organization,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        changes = {
            field: {
                'from': getattr(organization, field),
                'to': value,
            }
            for field, value in serializer.validated_data.items()
        }
        serializer.save()
        record_activity(
            organization=organization, actor=request.user,
            action='organization_settings_updated',
            target_type='organization', target_id=organization.id,
            changes=changes,
        )
        return Response(OrganizationSerializer(
            organization,
            context={'request': request},
        ).data)


class OrganizationLogoView(APIView):
    permission_classes = [IsAuthenticated]

    @enforce_csrf
    def patch(self, request, organization_id):
        organization = get_organization_or_404(organization_id)
        actor = require_member(organization, request.user)
        require_management(actor)
        serializer = OrganizationLogoSerializer(
            organization,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        record_activity(
            organization=organization, actor=request.user,
            action='organization_logo_updated',
            target_type='organization', target_id=organization.id,
        )
        return Response(OrganizationSerializer(
            organization,
            context={'request': request},
        ).data)


class OrganizationMemberListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_organization(self):
        organization = get_organization_or_404(
            self.kwargs['organization_id']
        )
        require_member(organization, self.request.user)
        return organization

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return OrganizationMemberCreateSerializer
        return OrganizationMemberSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['organization'] = self.get_organization()
        return context

    def get_queryset(self):
        organization = self.get_organization()
        return OrganizationMember.objects.filter(
            organization=organization,
        ).select_related('user')

    def create(self, request, *args, **kwargs):
        organization = self.get_organization()
        actor = require_member(organization, request.user)
        require_management(actor)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        member = serializer.save()
        record_activity(
            organization=organization, actor=request.user,
            action='member_added', target_type='member',
            target_id=member.user_id, changes={'role': member.role},
        )
        return Response(
            OrganizationMemberSerializer(
                member,
                context={'request': request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class OrganizationMemberDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_context(self):
        organization = get_organization_or_404(
            self.kwargs['organization_id']
        )
        actor = require_member(organization, self.request.user)
        target = get_object_or_404(
            OrganizationMember.objects.select_related('user'),
            organization=organization,
            user_id=self.kwargs['user_id'],
        )
        return organization, actor, target

    def patch(self, request, organization_id, user_id):
        organization, actor, target = self.get_context()
        serializer = OrganizationMemberUpdateSerializer(
            target,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        new_role = serializer.validated_data['role']
        require_role_update(actor, target, new_role)
        old_role = target.role
        serializer.save()
        record_activity(
            organization=organization, actor=request.user,
            action='member_role_changed', target_type='member',
            target_id=target.user_id,
            changes={'role': {'from': old_role, 'to': new_role}},
        )
        return Response(
            OrganizationMemberSerializer(
                target,
                context={'request': request},
            ).data
        )

    def delete(self, request, organization_id, user_id):
        organization, actor, target = self.get_context()
        require_removal(actor, target)
        record_activity(
            organization=organization, actor=request.user,
            action='member_removed', target_type='member',
            target_id=target.user_id, changes={'role': target.role},
        )
        target.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrganizationOwnershipTransferView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, organization_id):
        organization = get_organization_or_404(organization_id)
        actor = require_member(organization, request.user)
        serializer = OrganizationOwnershipTransferSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        target = get_object_or_404(
            OrganizationMember.objects.select_related('user'),
            organization=organization,
            user_id=serializer.validated_data['user_id'],
        )
        require_transfer(actor, target)

        record_activity(
            organization=organization, actor=request.user,
            action='ownership_transferred', target_type='organization',
            target_id=organization.id,
            changes={'new_owner_id': str(target.user_id)},
        )

        organization.owner = target.user
        organization.save(update_fields=['owner', 'updated_at'])
        actor.role = OrganizationMember.Role.ADMIN
        actor.save(update_fields=['role', 'updated_at'])
        target.role = OrganizationMember.Role.OWNER
        target.save(update_fields=['role', 'updated_at'])

        return Response(
            OrganizationMemberSerializer(
                target,
                context={'request': request},
            ).data
        )
