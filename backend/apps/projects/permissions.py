from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied

from apps.organizations.models import OrganizationMember

from .models import Project, ProjectMember

PROJECT_MANAGEMENT_ROLES = {
    OrganizationMember.Role.OWNER,
    OrganizationMember.Role.ADMIN,
    OrganizationMember.Role.PROJECT_MANAGER,
}


def get_project_or_404(project_id):
    return get_object_or_404(
        Project.objects.select_related(
            'organization',
            'project_manager',
            'created_by',
        ),
        pk=project_id,
        deleted_at__isnull=True,
    )


def require_project_management(membership, project=None):
    if membership.role in PROJECT_MANAGEMENT_ROLES:
        return
    if project and ProjectMember.objects.filter(
        project=project,
        user=membership.user,
        role=ProjectMember.Role.PROJECT_MANAGER,
    ).exists():
        return
    if membership.role not in PROJECT_MANAGEMENT_ROLES:
        raise PermissionDenied(
            'Only organization owners, admins, and project managers '
            'can manage projects.'
        )


def get_project_member_or_404(project, user):
    return get_object_or_404(
        ProjectMember.objects.select_related('user'),
        project=project,
        user=user,
    )


def require_project_access(project, organization_membership):
    user = organization_membership.user
    if organization_membership.role in {
        OrganizationMember.Role.OWNER,
        OrganizationMember.Role.ADMIN,
        OrganizationMember.Role.PROJECT_MANAGER,
    }:
        return
    if project.project_manager_id == user.id:
        return
    if ProjectMember.objects.filter(project=project, user=user).exists():
        return
    raise PermissionDenied(
        'You are not a member of this project.'
    )


def require_project_member_management(project, organization_membership, user):
    if organization_membership.role in {
        OrganizationMember.Role.OWNER,
        OrganizationMember.Role.ADMIN,
        OrganizationMember.Role.PROJECT_MANAGER,
    }:
        return
    if project.project_manager_id == user.id:
        return
    project_member = ProjectMember.objects.filter(
        project=project,
        user=user,
        role=ProjectMember.Role.PROJECT_MANAGER,
    ).exists()
    if not project_member:
        raise PermissionDenied(
            'Only project managers can manage project members.'
        )
