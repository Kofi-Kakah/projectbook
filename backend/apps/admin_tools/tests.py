from time import perf_counter

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.activity.models import Activity
from apps.files.models import StoredFile
from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project
from apps.tasks.models import Task

User = get_user_model()


class OrganizationAdminOverviewTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user(
            email='owner-admin@example.com', username='owner-admin',
            password='Strong-test-password-123', email_verified=True,
        )
        self.member = User.objects.create_user(
            email='member-admin@example.com', username='member-admin',
            password='Strong-test-password-123', email_verified=True,
        )
        self.org = Organization.objects.create(
            name='Admin Workspace', slug='admin-workspace', owner=self.owner,
        )
        OrganizationMember.objects.create(
            organization=self.org, user=self.owner,
            role=OrganizationMember.Role.OWNER,
        )
        OrganizationMember.objects.create(
            organization=self.org, user=self.member,
        )
        project = Project.objects.create(
            organization=self.org, name='Launch', key='LAUNCH',
            status=Project.Status.ACTIVE,
        )
        Task.objects.create(project=project, title='Ship', key='LAUNCH-1')
        StoredFile.objects.create(
            organization=self.org, uploaded_by=self.owner,
            original_filename='plan.pdf', display_filename='plan.pdf',
            storage_key='admin/plan.pdf', file_size=2048,
        )
        self.url = f'/api/v1/organizations/{self.org.id}/admin/overview/'

    def test_owner_receives_scoped_administration_totals(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['members']['total'], 2)
        self.assertEqual(response.data['projects']['by_status']['active'], 1)
        self.assertEqual(response.data['tasks']['total'], 1)
        self.assertEqual(response.data['storage']['bytes_used'], 2048)

    def test_regular_member_is_forbidden(self):
        self.client.force_authenticate(self.member)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_other_tenant_member_cannot_view_overview(self):
        other = User.objects.create_user(
            email='other-admin@example.com', username='other-admin',
            password='Strong-test-password-123', email_verified=True,
        )
        self.client.force_authenticate(other)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_profile_admin_endpoints_query_count_and_database_time(self):
        Activity.objects.bulk_create([
            Activity(
                organization=self.org,
                actor=self.owner,
                action=f'profiled_event_{index}',
                target_type='organization',
            )
            for index in range(25)
        ])
        token = AccessToken.for_user(self.owner)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        endpoints = {
            'overview': self.url,
            'audit-logs': f'/api/v1/organizations/{self.org.id}/audit-logs/',
            'organization detail': f'/api/v1/organizations/{self.org.id}/',
        }

        for label, url in endpoints.items():
            with self.subTest(endpoint=label):
                query_times = []

                def measure_query(execute, sql, params, many, context):
                    started = perf_counter()
                    try:
                        return execute(sql, params, many, context)
                    finally:
                        query_times.append((perf_counter() - started) * 1000)

                with connection.execute_wrapper(measure_query):
                    with CaptureQueriesContext(connection) as queries:
                        request_started = perf_counter()
                        response = self.client.get(url)
                        request_ms = (perf_counter() - request_started) * 1000
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertLess(request_ms, 300, f'{label} took {request_ms:.1f} ms')
                query_ms = [round(value, 3) for value in query_times]
                print(
                    f'{label}: {len(query_ms)} SQL queries; '
                    f'{request_ms:.1f} ms request; '
                    f'{sum(query_ms):.2f} ms total DB time; '
                    f'per-query ms={query_ms}'
                )
