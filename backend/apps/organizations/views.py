from django.db import transaction
from django.db.models import Exists, OuterRef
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
    get_org_and_membership,
    require_management,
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
        membership_exists = OrganizationMember.objects.filter(
            organization_id=OuterRef('pk'),
            user_id=self.request.user.pk,
        )
        return Organization.objects.filter(
            Exists(membership_exists),
        ).select_related('owner')


class OrganizationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_context(self, organization_id):
        return get_org_and_membership(organization_id, self.request.user)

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
        organization, actor = get_org_and_membership(
            organization_id,
            request.user,
        )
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

    def get_organization_and_actor(self):
        cached = getattr(self, '_org_ctx', None)
        if cached is not None:
            return cached
        ctx = get_org_and_membership(
            self.kwargs['organization_id'],
            self.request.user,
        )
        self._org_ctx = ctx
        return ctx

    def get_organization(self):
        return self.get_organization_and_actor()[0]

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
        organization, actor = self.get_organization_and_actor()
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
        organization, actor = get_org_and_membership(
            self.kwargs['organization_id'],
            self.request.user,
        )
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
        organization, actor = get_org_and_membership(
            organization_id,
            request.user,
        )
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
