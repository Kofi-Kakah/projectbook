from django.urls import path

from apps.invitations.views import (
    OrganizationInvitationListCreateView,
    OrganizationInvitationRevokeView,
)

from .views import (
    OrganizationCreateView,
    OrganizationMemberDetailView,
    OrganizationMemberListCreateView,
    OrganizationOwnershipTransferView,
)

urlpatterns = [
    path('', OrganizationCreateView.as_view(), name='organization-create'),
    path(
        '<uuid:organization_id>/members/',
        OrganizationMemberListCreateView.as_view(),
        name='organization-members',
    ),
    path(
        '<uuid:organization_id>/members/<uuid:user_id>/',
        OrganizationMemberDetailView.as_view(),
        name='organization-member-detail',
    ),
    path(
        '<uuid:organization_id>/transfer-ownership/',
        OrganizationOwnershipTransferView.as_view(),
        name='organization-transfer-ownership',
    ),
    path(
        '<uuid:organization_id>/invitations/',
        OrganizationInvitationListCreateView.as_view(),
        name='organization-invitations',
    ),
    path(
        '<uuid:organization_id>/invitations/<uuid:invitation_id>/revoke/',
        OrganizationInvitationRevokeView.as_view(),
        name='organization-invitation-revoke',
    ),
]
