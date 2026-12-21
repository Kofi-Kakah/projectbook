from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.services import create_notification
from apps.activity.services import record_activity
from apps.organizations.permissions import (
    get_org_and_membership,
    require_management,
)

from .models import OrganizationInvitation
from .serializers import (
    InvitationAcceptSerializer,
    InvitationRejectSerializer,
    OrganizationInvitationCreateSerializer,
    OrganizationInvitationSerializer,
)

User = get_user_model()


class OrganizationInvitationListCreateView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = OrganizationInvitationSerializer

    def get_organization(self):
        cached = getattr(self, '_organization', None)
        if cached is not None:
            return cached
        organization, actor = get_org_and_membership(
            self.kwargs['organization_id'],
            self.request.user,
        )
        require_management(actor)
        self._organization = organization
        return organization

    def get_queryset(self):
        organization = self.get_organization()
        return OrganizationInvitation.objects.filter(
            organization=organization,
        ).select_related('invited_by')

    def post(self, request, *args, **kwargs):
        organization = self.get_organization()
        serializer = OrganizationInvitationCreateSerializer(
            data=request.data,
            context={
                'request': request,
                'organization': organization,
            },
        )
        serializer.is_valid(raise_exception=True)
        invitation = serializer.save()
        record_activity(
            organization=organization, actor=request.user,
            action='invitation_created', target_type='invitation',
            target_id=invitation.id,
            changes={'email': invitation.email, 'role': invitation.role},
        )
        recipient = User.objects.filter(
            email__iexact=invitation.email,
            is_active=True,
        ).first()
        if recipient:
            create_notification(
                organization=invitation.organization,
                recipient=recipient,
                event_type='organization_invitation',
                title='Organization invitation',
                message=(
                    f'You were invited to join {invitation.organization.name}.'
                ),
                data={'invitation_id': str(invitation.id)},
            )
        return Response(
            OrganizationInvitationSerializer(
                invitation,
                context={'request': request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class OrganizationInvitationRevokeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, organization_id, invitation_id):
        organization, actor = get_org_and_membership(
            organization_id,
            request.user,
        )
        require_management(actor)
        invitation = get_object_or_404(
            OrganizationInvitation,
            organization=organization,
            pk=invitation_id,
            status=OrganizationInvitation.Status.PENDING,
        )
        invitation.status = OrganizationInvitation.Status.REVOKED
        invitation.revoked_at = timezone.now()
        invitation.save(update_fields=[
            'status',
            'revoked_at',
            'updated_at',
        ])
        record_activity(
            organization=organization, actor=request.user,
            action='invitation_revoked', target_type='invitation',
            target_id=invitation.id, changes={'email': invitation.email},
        )
        return Response(
            OrganizationInvitationSerializer(
                invitation,
                context={'request': request},
            ).data
        )


class InvitationAcceptView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = InvitationAcceptSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        invitation = serializer.save()
        return Response(
            OrganizationInvitationSerializer(
                invitation,
                context={'request': request},
            ).data
        )


class InvitationRejectView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = InvitationRejectSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        invitation = serializer.save()
        return Response(
            OrganizationInvitationSerializer(
                invitation,
                context={'request': request},
            ).data
        )
