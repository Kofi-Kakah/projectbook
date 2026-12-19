from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied

from .models import Organization, OrganizationMember

MANAGEMENT_ROLES = {
    OrganizationMember.Role.OWNER,
    OrganizationMember.Role.ADMIN,
}


def get_organization_or_404(organization_id):
    return get_object_or_404(Organization, pk=organization_id)


def get_membership_or_404(organization, user):
    return get_object_or_404(
        OrganizationMember.objects.select_related('user'),
        organization=organization,
        user=user,
    )


def require_member(organization, user):
    return get_membership_or_404(organization, user)


def require_management(member):
    if member.role not in MANAGEMENT_ROLES:
        raise PermissionDenied(
            'Only organization owners and admins can manage members.'
        )


def require_role_update(actor, target, new_role):
    require_management(actor)

    if target.role == OrganizationMember.Role.OWNER:
        raise PermissionDenied('The organization owner role cannot be changed.')

    if new_role == OrganizationMember.Role.OWNER:
        raise PermissionDenied(
            'Use the ownership transfer endpoint to assign the owner role.'
        )

    if (
        actor.role == OrganizationMember.Role.ADMIN
        and target.role == OrganizationMember.Role.ADMIN
    ):
        raise PermissionDenied(
            'Admins cannot change another admin\'s role.'
        )


def require_removal(actor, target):
    require_management(actor)

    if target.role == OrganizationMember.Role.OWNER:
        raise PermissionDenied('The organization owner cannot be removed.')

    if actor.role == OrganizationMember.Role.ADMIN:
        if target.role == OrganizationMember.Role.ADMIN:
            if actor.pk != target.pk:
                raise PermissionDenied(
                    'Admins cannot remove another admin.'
                )


def require_transfer(actor, target):
    if actor.role != OrganizationMember.Role.OWNER:
        raise PermissionDenied(
            'Only the organization owner can transfer ownership.'
        )
    if actor.pk == target.pk:
        raise PermissionDenied(
            'The organization owner cannot transfer ownership to themselves.'
        )
