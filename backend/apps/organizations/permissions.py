from django.core.cache import cache
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied

from .models import Organization, OrganizationMember

MANAGEMENT_ROLES = {
    OrganizationMember.Role.OWNER,
    OrganizationMember.Role.ADMIN,
}

MEMBERSHIP_CACHE_TTL_SECONDS = 60
_MEMBERSHIP_CACHE_PREFIX = 'auth:org_member:'


def membership_cache_key(organization_id, user_id):
    return f'{_MEMBERSHIP_CACHE_PREFIX}{organization_id}:{user_id}'


def invalidate_membership_cache(organization_id, user_id=None):
    if organization_id is None:
        return
    if user_id is not None:
        cache.delete(membership_cache_key(organization_id, user_id))


def get_organization_or_404(organization_id):
    return get_object_or_404(Organization, pk=organization_id)


def get_org_and_membership(organization_id, user):
    """Fetch organization and user membership in one query (or from cache).

    Returns (organization, membership), raising 404 if either is missing.
    """
    key = membership_cache_key(organization_id, user.pk)
    cached = cache.get(key)
    if cached is not None:
        return cached.organization, cached

    membership = get_object_or_404(
        OrganizationMember.objects.select_related('organization', 'user'),
        organization_id=organization_id,
        user=user,
    )
    cache.set(key, membership, timeout=MEMBERSHIP_CACHE_TTL_SECONDS)
    return membership.organization, membership


def get_membership_or_404(organization, user):
    org_id = organization.pk if isinstance(organization, Organization) else organization
    key = membership_cache_key(org_id, user.pk)
    cached = cache.get(key)
    if cached is not None:
        return cached

    membership = get_object_or_404(
        OrganizationMember.objects.select_related('organization', 'user'),
        organization_id=org_id,
        user=user,
    )
    cache.set(key, membership, timeout=MEMBERSHIP_CACHE_TTL_SECONDS)
    return membership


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
