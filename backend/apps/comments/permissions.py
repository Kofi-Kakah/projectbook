from rest_framework.exceptions import PermissionDenied

from apps.organizations.permissions import require_member
from apps.projects.permissions import (
    require_project_access,
    require_project_management,
)


def require_comment_access(comment, user):
    membership = require_member(comment.project.organization, user)
    require_project_access(comment.project, membership)
    return membership


def require_comment_management(comment, user, membership=None):
    membership = membership or require_comment_access(comment, user)
    if comment.author_id == user.id:
        return membership
    try:
        require_project_management(membership, comment.project)
    except PermissionDenied as exc:
        raise PermissionDenied(
            'Only the comment author or a project manager can change this comment.'
        ) from exc
    return membership
