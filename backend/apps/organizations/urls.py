from django.urls import path

from apps.activity.views import (
    OrganizationActivityFeedView,
    OrganizationAuditLogView,
)
from apps.invitations.views import (
    OrganizationInvitationListCreateView,
    OrganizationInvitationRevokeView,
)
from apps.admin_tools.views import OrganizationAdminOverviewView

from .views import (
    OrganizationCreateView,
    OrganizationDetailView,
    OrganizationListView,
    OrganizationLogoView,
    OrganizationMemberDetailView,
    OrganizationMemberListCreateView,
    OrganizationOwnershipTransferView,
)

urlpatterns = [
    path(
        '<uuid:organization_id>/admin/overview/',
        OrganizationAdminOverviewView.as_view(),
        name='organization-admin-overview',
    ),
    path('', OrganizationListView.as_view(), name='organization-list'),
    path('create/', OrganizationCreateView.as_view(), name='organization-create'),
    path(
        '<uuid:organization_id>/',
        OrganizationDetailView.as_view(),
        name='organization-detail',
    ),
    path(
        '<uuid:organization_id>/logo/',
        OrganizationLogoView.as_view(),
        name='organization-logo',
    ),
    path(
        '<uuid:organization_id>/activity/',
        OrganizationActivityFeedView.as_view(),
        name='organization-activity-feed',
    ),
    path(
        '<uuid:organization_id>/audit-logs/',
        OrganizationAuditLogView.as_view(),
        name='organization-audit-logs',
    ),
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
