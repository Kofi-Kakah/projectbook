from django.db.models import Sum
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.files.models import StoredFile
from apps.invitations.models import OrganizationInvitation
from apps.organizations.models import Organization, OrganizationMember
from apps.organizations.permissions import require_management
from apps.projects.models import Project
from apps.tasks.models import Task


class OrganizationAdminOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, organization_id):
        organization = get_object_or_404(Organization, pk=organization_id)
        membership = get_object_or_404(
            OrganizationMember,
            organization=organization,
            user=request.user,
        )
        require_management(membership)

        projects = Project.objects.filter(
            organization=organization,
            deleted_at__isnull=True,
        )
        tasks = Task.objects.filter(
            project__organization=organization,
            project__deleted_at__isnull=True,
            deleted_at__isnull=True,
        )
        files = StoredFile.objects.filter(
            organization=organization,
            deleted_at__isnull=True,
        )
        return Response({
            'members': {
                'total': OrganizationMember.objects.filter(
                    organization=organization,
                ).count(),
                'by_role': {
                    role: OrganizationMember.objects.filter(
                        organization=organization,
                        role=role,
                    ).count()
                    for role, _label in OrganizationMember.Role.choices
                },
                'pending_invitations': OrganizationInvitation.objects.filter(
                    organization=organization,
                    status=OrganizationInvitation.Status.PENDING,
                ).count(),
            },
            'projects': {
                'total': projects.count(),
                'by_status': {
                    status: projects.filter(status=status).count()
                    for status, _label in Project.Status.choices
                },
            },
            'tasks': {
                'total': tasks.count(),
                'by_status': {
                    status: tasks.filter(status=status).count()
                    for status, _label in Task.Status.choices
                },
            },
            'storage': {
                'files': files.count(),
                'bytes_used': files.aggregate(total=Sum('file_size'))['total'] or 0,
            },
        })
