from django.core.cache import cache
from django.db.models import Count, Q, Subquery, Sum
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.files.models import StoredFile
from apps.invitations.models import OrganizationInvitation
from apps.organizations.models import Organization, OrganizationMember
from apps.organizations.permissions import (
    get_org_and_membership,
    require_management,
)
from apps.projects.models import Project
from apps.tasks.models import Task


class OrganizationAdminOverviewView(APIView):
    permission_classes = [IsAuthenticated]
    cache_seconds = 45

    def get(self, request, organization_id):
        organization, membership = get_org_and_membership(
            organization_id,
            request.user,
        )
        require_management(membership)
        cache_key = f'organization-admin-overview:{organization.pk}'
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)

        org_pk = organization.pk
        member_base = OrganizationMember.objects.filter(organization_id=org_pk).values('organization_id')
        project_base = Project.objects.filter(organization_id=org_pk, deleted_at__isnull=True).values('organization_id')
        task_base = Task.objects.filter(
            project__organization_id=org_pk,
            project__deleted_at__isnull=True,
            deleted_at__isnull=True,
        ).values('project__organization_id')
        file_base = StoredFile.objects.filter(organization_id=org_pk, deleted_at__isnull=True).values('organization_id')
        invite_base = OrganizationInvitation.objects.filter(
            organization_id=org_pk,
            status=OrganizationInvitation.Status.PENDING,
        ).values('organization_id')

        annotations = {
            'members_total': Subquery(
                member_base.annotate(c=Count('pk')).values('c')[:1]
            ),
            'pending_invitations': Subquery(
                invite_base.annotate(c=Count('pk')).values('c')[:1]
            ),
            'projects_total': Subquery(
                project_base.annotate(c=Count('pk')).values('c')[:1]
            ),
            'tasks_total': Subquery(
                task_base.annotate(c=Count('pk')).values('c')[:1]
            ),
            'files_total': Subquery(
                file_base.annotate(c=Count('pk')).values('c')[:1]
            ),
            'files_bytes': Subquery(
                file_base.annotate(s=Sum('file_size')).values('s')[:1]
            ),
        }
        for role, _label in OrganizationMember.Role.choices:
            annotations[f'member_role_{role}'] = Subquery(
                member_base.annotate(c=Count('pk', filter=Q(role=role))).values('c')[:1]
            )
        for project_status, _label in Project.Status.choices:
            annotations[f'project_status_{project_status}'] = Subquery(
                project_base.annotate(c=Count('pk', filter=Q(status=project_status))).values('c')[:1]
            )
        for task_status, _label in Task.Status.choices:
            annotations[f'task_status_{task_status}'] = Subquery(
                task_base.annotate(c=Count('pk', filter=Q(status=task_status))).values('c')[:1]
            )

        summary = Organization.objects.filter(pk=org_pk).values('pk').annotate(
            **annotations
        ).get()

        result = {
            'members': {
                'total': summary['members_total'] or 0,
                'by_role': {
                    role: summary[f'member_role_{role}'] or 0
                    for role, _label in OrganizationMember.Role.choices
                },
                'pending_invitations': summary['pending_invitations'] or 0,
            },
            'projects': {
                'total': summary['projects_total'] or 0,
                'by_status': {
                    project_status: summary[f'project_status_{project_status}'] or 0
                    for project_status, _label in Project.Status.choices
                },
            },
            'tasks': {
                'total': summary['tasks_total'] or 0,
                'by_status': {
                    task_status: summary[f'task_status_{task_status}'] or 0
                    for task_status, _label in Task.Status.choices
                },
            },
            'storage': {
                'files': summary['files_total'] or 0,
                'bytes_used': summary['files_bytes'] or 0,
            },
        }
        cache.set(cache_key, result, timeout=self.cache_seconds)
        return Response(result)
