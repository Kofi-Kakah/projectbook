from datetime import date, timedelta
from time import perf_counter

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework import status
from rest_framework.test import APITestCase

from apps.organizations.models import Organization, OrganizationMember

from .models import Project, ProjectActivity, ProjectMember

User = get_user_model()


class ProjectManagementAPITests(APITestCase):
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user(
            email='owner@example.com',
            username='owner',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.member = User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.organization = Organization.objects.create(
            name='Product Team',
            slug='product-team',
            owner=self.owner,
        )
        OrganizationMember.objects.create(
            organization=self.organization,
            user=self.owner,
            role=OrganizationMember.Role.OWNER,
        )
        OrganizationMember.objects.create(
            organization=self.organization,
            user=self.member,
            role=OrganizationMember.Role.MEMBER,
        )
        self.client.force_authenticate(user=self.owner)

    def csrf_headers(self):
        response = self.client.get('/api/v1/auth/csrf/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return {
            'HTTP_X_CSRFTOKEN': self.client.cookies['csrftoken'].value,
        }

    def test_create_project_sets_organization_and_creator(self):
        response = self.client.post(
            '/api/v1/projects/',
            {
                'organization_id': str(self.organization.id),
                'name': 'Website Redesign',
                'description': 'Redesign the public website',
                'priority': Project.Priority.HIGH,
                'deadline': str(date.today() + timedelta(days=30)),
                'project_manager_id': str(self.owner.id),
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['organization'], str(
            self.organization.id
        ))
        self.assertEqual(response.data['key'], 'WEBSITEREDESIGN')
        self.assertEqual(response.data['created_by'], str(self.owner.id))
        project = Project.objects.get(pk=response.data['id'])
        self.assertEqual(project.organization, self.organization)
        self.assertEqual(project.created_by, self.owner)
        self.assertTrue(ProjectActivity.objects.filter(
            project=project,
            action='created',
        ).exists())
        self.assertTrue(ProjectMember.objects.filter(
            project=project,
            user=self.owner,
            role=ProjectMember.Role.PROJECT_MANAGER,
        ).exists())

    def test_create_project_requires_organization_member(self):
        outsider = User.objects.create_user(
            email='outsider@example.com',
            username='outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=outsider)

        response = self.client.post(
            '/api/v1/projects/',
            {
                'organization_id': str(self.organization.id),
                'name': 'Hidden Project',
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_regular_member_cannot_create_project(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.post(
            '/api/v1/projects/',
            {
                'organization_id': str(self.organization.id),
                'name': 'Unauthorized Project',
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_project_key_is_unique_per_organization(self):
        Project.objects.create(
            organization=self.organization,
            name='Website Redesign',
            key='WEBSITEREDESIGN',
            created_by=self.owner,
        )

        response = self.client.post(
            '/api/v1/projects/',
            {
                'organization_id': str(self.organization.id),
                'name': 'Website Redesign',
                'key': 'WEBSITEREDESIGN',
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['key'], 'WEBSITEREDESIGN-2')

    def test_update_project_records_activity(self):
        project = Project.objects.create(
            organization=self.organization,
            name='Website Redesign',
            key='WEBSITEREDESIGN',
            created_by=self.owner,
        )

        response = self.client.patch(
            f'/api/v1/projects/{project.id}/',
            {
                'name': 'Website Refresh',
                'status': Project.Status.ACTIVE,
                'progress_percentage': 35,
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Website Refresh')
        self.assertEqual(response.data['progress_percentage'], 35)
        self.assertTrue(ProjectActivity.objects.filter(
            project=project,
            action='updated',
        ).exists())

    def test_completed_project_progress_is_100(self):
        project = Project.objects.create(
            organization=self.organization,
            name='Website Redesign',
            key='WEBSITEREDESIGN',
            created_by=self.owner,
        )

        response = self.client.patch(
            f'/api/v1/projects/{project.id}/',
            {
                'status': Project.Status.COMPLETED,
                'progress_percentage': 25,
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['progress_percentage'], 100)

    def test_project_manager_must_be_organization_member(self):
        outsider = User.objects.create_user(
            email='outsider@example.com',
            username='outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )

        response = self.client.post(
            '/api/v1/projects/',
            {
                'organization_id': str(self.organization.id),
                'name': 'Website Redesign',
                'project_manager_id': str(outsider.id),
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_archive_restore_and_soft_delete_project(self):
        project = Project.objects.create(
            organization=self.organization,
            name='Website Redesign',
            key='WEBSITEREDESIGN',
            created_by=self.owner,
        )

        archive_response = self.client.post(
            f'/api/v1/projects/{project.id}/archive/',
            **self.csrf_headers(),
        )
        self.assertEqual(archive_response.status_code, status.HTTP_200_OK)
        project.refresh_from_db()
        self.assertIsNotNone(project.archived_at)

        restore_response = self.client.post(
            f'/api/v1/projects/{project.id}/restore/',
            **self.csrf_headers(),
        )
        self.assertEqual(restore_response.status_code, status.HTTP_200_OK)
        project.refresh_from_db()
        self.assertIsNone(project.archived_at)

        delete_response = self.client.delete(
            f'/api/v1/projects/{project.id}/',
            **self.csrf_headers(),
        )
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        project.refresh_from_db()
        self.assertIsNotNone(project.deleted_at)

    def test_project_list_is_organization_scoped(self):
        other_owner = User.objects.create_user(
            email='other-owner@example.com',
            username='other-owner',
            password='Strong-test-password-123',
            email_verified=True,
        )
        other_organization = Organization.objects.create(
            name='Other Team',
            slug='other-team',
            owner=other_owner,
        )
        Project.objects.create(
            organization=self.organization,
            name='Visible Project',
            key='VISIBLE',
            created_by=self.owner,
        )
        Project.objects.create(
            organization=other_organization,
            name='Hidden Project',
            key='HIDDEN',
            created_by=other_owner,
        )

        response = self.client.get(
            '/api/v1/projects/',
            {'organization_id': str(self.organization.id)},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['name'], 'Visible Project')

    def test_project_list_query_count_stays_constant_with_many_projects(self):
        Project.objects.bulk_create([
            Project(
                organization=self.organization,
                name=f'Load test project {index}',
                key=f'LOADTEST{index}',
                created_by=self.owner,
                progress_percentage=index % 101,
            )
            for index in range(30)
        ])

        started = perf_counter()
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(
                '/api/v1/projects/',
                {'organization_id': str(self.organization.id)},
            )
        elapsed_ms = (perf_counter() - started) * 1000
        print(
            'Project list profile: '
            f'{len(queries)} SQL queries, {elapsed_ms:.1f} ms for 30 projects'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 30)
        self.assertLessEqual(len(queries), 5, queries.captured_queries)
        self.assertLess(elapsed_ms, 300, f'List took {elapsed_ms:.1f} ms')

    def test_project_activity_list(self):
        project = Project.objects.create(
            organization=self.organization,
            name='Website Redesign',
            key='WEBSITEREDESIGN',
            created_by=self.owner,
        )
        ProjectActivity.objects.create(
            project=project,
            actor=self.owner,
            action='created',
            changes={'name': project.name},
        )

        response = self.client.get(
            f'/api/v1/projects/{project.id}/activities/'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['action'], 'created')


class ProjectMembershipAPITests(APITestCase):
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user(
            email='owner@example.com',
            username='owner',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.member = User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.organization = Organization.objects.create(
            name='Product Team',
            slug='product-team',
            owner=self.owner,
        )
        OrganizationMember.objects.create(
            organization=self.organization,
            user=self.owner,
            role=OrganizationMember.Role.OWNER,
        )
        OrganizationMember.objects.create(
            organization=self.organization,
            user=self.member,
            role=OrganizationMember.Role.MEMBER,
        )
        self.project = Project.objects.create(
            organization=self.organization,
            name='Website Redesign',
            key='WEBSITEREDESIGN',
            created_by=self.owner,
        )
        self.client.force_authenticate(user=self.owner)

    def csrf_headers(self):
        response = self.client.get('/api/v1/auth/csrf/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return {
            'HTTP_X_CSRFTOKEN': self.client.cookies['csrftoken'].value,
        }

    def test_owner_can_add_project_member(self):
        response = self.client.post(
            f'/api/v1/projects/{self.project.id}/members/',
            {
                'email': self.member.email,
                'role': ProjectMember.Role.MEMBER,
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(ProjectMember.objects.filter(
            project=self.project,
            user=self.member,
            role=ProjectMember.Role.MEMBER,
        ).exists())

    def test_project_member_can_retrieve_project(self):
        ProjectMember.objects.create(
            project=self.project,
            user=self.member,
            role=ProjectMember.Role.MEMBER,
        )
        self.client.force_authenticate(user=self.member)

        response = self.client.get(
            f'/api/v1/projects/{self.project.id}/'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_non_member_cannot_retrieve_project(self):
        outsider = User.objects.create_user(
            email='outsider@example.com',
            username='outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=outsider)

        response = self.client.get(
            f'/api/v1/projects/{self.project.id}/'
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_regular_organization_member_cannot_retrieve_project(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.get(
            f'/api/v1/projects/{self.project.id}/'
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_regular_member_cannot_add_project_member(self):
        ProjectMember.objects.create(
            project=self.project,
            user=self.member,
            role=ProjectMember.Role.MEMBER,
        )
        another = User.objects.create_user(
            email='another@example.com',
            username='another',
            password='Strong-test-password-123',
            email_verified=True,
        )
        OrganizationMember.objects.create(
            organization=self.organization,
            user=another,
            role=OrganizationMember.Role.MEMBER,
        )
        self.client.force_authenticate(user=self.member)

        response = self.client.post(
            f'/api/v1/projects/{self.project.id}/members/',
            {
                'email': another.email,
                'role': ProjectMember.Role.MEMBER,
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_update_and_remove_project_member(self):
        membership = ProjectMember.objects.create(
            project=self.project,
            user=self.member,
            role=ProjectMember.Role.MEMBER,
        )

        response = self.client.patch(
            (
                f'/api/v1/projects/{self.project.id}/members/'
                f'{self.member.id}/'
            ),
            {'role': ProjectMember.Role.GUEST},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        membership.refresh_from_db()
        self.assertEqual(membership.role, ProjectMember.Role.GUEST)

        response = self.client.delete(
            (
                f'/api/v1/projects/{self.project.id}/members/'
                f'{self.member.id}/'
            ),
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(ProjectMember.objects.filter(
            project=self.project,
            user=self.member,
        ).exists())
