from rest_framework.exceptions import PermissionDenied

from apps.organizations.models import OrganizationMember


def require_file_management(stored_file, user, membership):
    if (
        stored_file.uploaded_by_id == user.id
        or membership.role in {
            OrganizationMember.Role.OWNER,
            OrganizationMember.Role.ADMIN,
        }
    ):
        return
    raise PermissionDenied(
        'Only the uploader or an organization owner/admin can manage this file.'
    )
