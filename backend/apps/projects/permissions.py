from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied

from apps.organizations.models import OrganizationMember

from .models import Project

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


def require_project_management(membership):
    if membership.role not in PROJECT_MANAGEMENT_ROLES:
        raise PermissionDenied(
            'Only organization owners, admins, and project managers '
            'can manage projects.'
        )
