from django.urls import path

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
]
