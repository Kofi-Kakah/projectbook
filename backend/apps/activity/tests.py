from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project, ProjectActivity, ProjectMember
from apps.tasks.models import Task, TaskActivity

from .models import Activity

User = get_user_model()


class OrganizationActivityFeedTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email='feed-owner@example.com',
            username='feed-owner',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.member = User.objects.create_user(
            email='feed-member@example.com',
            username='feed-member',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.organization = Organization.objects.create(
            name='Activity Team',
            slug='activity-team',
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
            name='Visible project',
            key='VIS',
            created_by=self.owner,
        )
        self.task = Task.objects.create(
            project=self.project,
            title='Visible task',
            key='VIS-1',
            created_by=self.owner,
        )
        ProjectMember.objects.create(
            project=self.project,
            user=self.member,
            role=ProjectMember.Role.MEMBER,
        )
        self.client.force_authenticate(user=self.owner)

    def feed_url(self, **query):
        url = f'/api/v1/organizations/{self.organization.id}/activity/'
        if query:
            return f'{url}?{"&".join(f"{key}={value}" for key, value in query.items())}'
        return url

    def test_project_and_task_activity_are_added_to_organization_feed(self):
        ProjectActivity.objects.create(
            project=self.project,
            actor=self.owner,
            action='updated',
            changes={'name': {'from': 'Before', 'to': 'After'}},
        )
        TaskActivity.objects.create(
            task=self.task,
            actor=self.owner,
            action='moved',
            changes={'status': {'from': 'todo', 'to': 'completed'}},
        )

        response = self.client.get(self.feed_url())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
        self.assertEqual(
            {entry['target_type'] for entry in response.data['results']},
            {'project', 'task'},
        )
        task_activity = next(
            entry for entry in response.data['results']
            if entry['target_type'] == 'task'
        )
        self.assertEqual(task_activity['task'], str(self.task.id))

    def test_feed_filters_and_hides_inaccessible_project_activity(self):
        ProjectActivity.objects.create(
            project=self.project,
            actor=self.owner,
            action='visible_event',
        )
        hidden_project = Project.objects.create(
            organization=self.organization,
            name='Hidden project',
            key='HID',
            created_by=self.owner,
        )
        ProjectActivity.objects.create(
            project=hidden_project,
            actor=self.owner,
            action='private_event',
        )

        self.client.force_authenticate(user=self.member)
        response = self.client.get(self.feed_url(action='visible_event'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['action'], 'visible_event')

        filtered_response = self.client.get(
            self.feed_url(project_id=self.project.id)
        )
        self.assertEqual(filtered_response.data['count'], 1)

    def test_member_without_project_access_cannot_filter_that_project(self):
        hidden_project = Project.objects.create(
            organization=self.organization,
            name='Hidden project',
            key='HID',
            created_by=self.owner,
        )
        self.client.force_authenticate(user=self.member)

        response = self.client.get(
            self.feed_url(project_id=hidden_project.id)
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_organization_membership_is_required(self):
        outsider = User.objects.create_user(
            email='feed-outsider@example.com',
            username='feed-outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=outsider)

        response = self.client.get(self.feed_url())

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_non_resource_activities_are_visible_to_organization_members(self):
        Activity.objects.create(
            organization=self.organization,
            actor=self.owner,
            action='file_uploaded',
            target_type='file',
            changes={'display_filename': 'brief.pdf'},
        )
        self.client.force_authenticate(user=self.member)

        response = self.client.get(self.feed_url())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['action'], 'file_uploaded')

    def test_audit_log_is_admin_only_and_contains_project_task_events(self):
        ProjectActivity.objects.create(
            project=self.project, actor=self.owner, action='updated',
            changes={'name': {'from': 'Before', 'to': 'After'}},
        )
        TaskActivity.objects.create(
            task=self.task, actor=self.owner, action='moved',
            changes={'status': {'from': 'todo', 'to': 'completed'}},
        )
        url = f'/api/v1/organizations/{self.organization.id}/audit-logs/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
        self.assertEqual(
            {(entry['target_type'], entry['action']) for entry in response.data['results']},
            {('project', 'updated'), ('task', 'moved')},
        )

        self.client.force_authenticate(user=self.member)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_audit_log_is_paginated_to_twenty_rows(self):
        Activity.objects.bulk_create([
            Activity(
                organization=self.organization,
                actor=self.owner,
                action=f'profiled_event_{index}',
                target_type='organization',
            )
            for index in range(23)
        ])
        url = f'/api/v1/organizations/{self.organization.id}/audit-logs/'

        first_page = self.client.get(url)
        self.assertEqual(first_page.status_code, status.HTTP_200_OK)
        self.assertEqual(first_page.data['count'], 23)
        self.assertEqual(len(first_page.data['results']), 20)
        self.assertIsNotNone(first_page.data['next'])

        second_page = self.client.get(url, {'page': 2, 'page_size': 20})
        self.assertEqual(second_page.status_code, status.HTTP_200_OK)
        self.assertEqual(len(second_page.data['results']), 3)
