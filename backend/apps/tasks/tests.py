from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.notifications.models import Notification
from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project, ProjectMember

from .models import Task, TaskActivity, TaskAssignee, TaskDependency

User = get_user_model()


class TaskManagementAPITests(APITestCase):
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
            key='WEB',
            created_by=self.owner,
        )
        ProjectMember.objects.create(
            project=self.project,
            user=self.member,
            role=ProjectMember.Role.MEMBER,
        )
        self.client.force_authenticate(user=self.owner)

    def csrf_headers(self):
        response = self.client.get('/api/v1/auth/csrf/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return {
            'HTTP_X_CSRFTOKEN': self.client.cookies['csrftoken'].value,
        }

    def test_create_task_sets_project_creator_and_key(self):
        response = self.client.post(
            '/api/v1/tasks/',
            {
                'project_id': str(self.project.id),
                'title': 'Design homepage',
                'description': 'Create the homepage mockup',
                'status': Task.Status.TODO,
                'priority': Task.Priority.HIGH,
                'due_date': str(date.today() + timedelta(days=10)),
                'labels': ['design', 'homepage', 'design'],
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['project'], str(self.project.id))
        self.assertEqual(response.data['key'], 'WEB-1')
        self.assertEqual(response.data['created_by'], str(self.owner.id))
        self.assertEqual(response.data['labels'], ['design', 'homepage'])
        task = Task.objects.get(pk=response.data['id'])
        self.assertTrue(TaskActivity.objects.filter(
            task=task,
            action='created',
        ).exists())

    def test_regular_project_member_cannot_create_task(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.post(
            '/api/v1/tasks/',
            {
                'project_id': str(self.project.id),
                'title': 'Unauthorized task',
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_non_member_cannot_retrieve_task(self):
        task = Task.objects.create(
            project=self.project,
            title='Design homepage',
            key='WEB-1',
            created_by=self.owner,
        )
        outsider = User.objects.create_user(
            email='outsider@example.com',
            username='outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=outsider)

        response = self.client.get(f'/api/v1/tasks/{task.id}/')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_task_records_activity(self):
        task = Task.objects.create(
            project=self.project,
            title='Design homepage',
            key='WEB-1',
            created_by=self.owner,
        )
        TaskAssignee.objects.create(
            task=task,
            user=self.member,
            assigned_by=self.owner,
        )

        response = self.client.patch(
            f'/api/v1/tasks/{task.id}/',
            {
                'title': 'Design landing page',
                'status': Task.Status.IN_PROGRESS,
                'priority': Task.Priority.URGENT,
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Design landing page')
        self.assertEqual(response.data['status'], 'in_progress')
        self.assertTrue(TaskActivity.objects.filter(
            task=task,
            action='updated',
        ).exists())
        self.assertTrue(Notification.objects.filter(
            recipient=self.member,
            event_type='task_status_changed',
            data__task_id=str(task.id),
        ).exists())

    def test_task_due_date_cannot_precede_start_date(self):
        response = self.client.post(
            '/api/v1/tasks/',
            {
                'project_id': str(self.project.id),
                'title': 'Invalid dates',
                'start_date': '2026-01-10',
                'due_date': '2026-01-09',
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_task_list_supports_filter_search_and_sorting(self):
        Task.objects.create(
            project=self.project,
            title='Design homepage',
            key='WEB-1',
            status=Task.Status.TODO,
            priority=Task.Priority.HIGH,
            created_by=self.owner,
        )
        Task.objects.create(
            project=self.project,
            title='Write release notes',
            key='WEB-2',
            status=Task.Status.IN_PROGRESS,
            priority=Task.Priority.LOW,
            created_by=self.owner,
        )

        response = self.client.get(
            '/api/v1/tasks/',
            {
                'project_id': str(self.project.id),
                'status': Task.Status.TODO,
                'search': 'homepage',
                'ordering': '-title',
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['title'], 'Design homepage')

    def test_soft_delete_task_and_activity(self):
        task = Task.objects.create(
            project=self.project,
            title='Design homepage',
            key='WEB-1',
            created_by=self.owner,
        )

        response = self.client.delete(
            f'/api/v1/tasks/{task.id}/',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        task.refresh_from_db()
        self.assertIsNotNone(task.deleted_at)
        self.assertTrue(TaskActivity.objects.filter(
            task=task,
            action='deleted',
        ).exists())

    def test_task_activity_list(self):
        task = Task.objects.create(
            project=self.project,
            title='Design homepage',
            key='WEB-1',
            created_by=self.owner,
        )
        TaskActivity.objects.create(
            task=task,
            actor=self.owner,
            action='created',
            changes={'title': task.title},
        )

        response = self.client.get(
            f'/api/v1/tasks/{task.id}/activities/'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['action'], 'created')

    def test_add_and_remove_task_assignee(self):
        task = Task.objects.create(
            project=self.project,
            title='Design homepage',
            key='WEB-1',
            created_by=self.owner,
        )

        response = self.client.post(
            f'/api/v1/tasks/{task.id}/assignees/',
            {'user_id': str(self.member.id)},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['user'], str(self.member.id))
        self.assertTrue(TaskAssignee.objects.filter(
            task=task,
            user=self.member,
        ).exists())
        self.assertTrue(Notification.objects.filter(
            recipient=self.member,
            organization=self.organization,
            event_type='task_assigned',
        ).exists())

        remove_response = self.client.delete(
            (
                f'/api/v1/tasks/{task.id}/assignees/'
                f'{self.member.id}/'
            ),
            **self.csrf_headers(),
        )
        self.assertEqual(
            remove_response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(TaskAssignee.objects.filter(
            task=task,
            user=self.member,
        ).exists())

    def test_assignee_must_be_project_member(self):
        task = Task.objects.create(
            project=self.project,
            title='Design homepage',
            key='WEB-1',
            created_by=self.owner,
        )
        outsider = User.objects.create_user(
            email='outsider@example.com',
            username='outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )

        response = self.client.post(
            f'/api/v1/tasks/{task.id}/assignees/',
            {'user_id': str(outsider.id)},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_regular_project_member_cannot_assign_task(self):
        task = Task.objects.create(
            project=self.project,
            title='Design homepage',
            key='WEB-1',
            created_by=self.owner,
        )
        self.client.force_authenticate(user=self.member)

        response = self.client.post(
            f'/api/v1/tasks/{task.id}/assignees/',
            {'user_id': str(self.member.id)},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_dependency_and_reject_cycle(self):
        first = Task.objects.create(
            project=self.project,
            title='First task',
            key='WEB-1',
            created_by=self.owner,
        )
        second = Task.objects.create(
            project=self.project,
            title='Second task',
            key='WEB-2',
            created_by=self.owner,
        )

        response = self.client.post(
            f'/api/v1/tasks/{second.id}/dependencies/',
            {'depends_on_id': str(first.id)},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(TaskDependency.objects.filter(
            task=second,
            depends_on=first,
        ).exists())

        cycle_response = self.client.post(
            f'/api/v1/tasks/{first.id}/dependencies/',
            {'depends_on_id': str(second.id)},
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(
            cycle_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_dependency_must_be_in_same_project(self):
        other_project = Project.objects.create(
            organization=self.organization,
            name='Other project',
            key='OTHER',
            created_by=self.owner,
        )
        task = Task.objects.create(
            project=self.project,
            title='First task',
            key='WEB-1',
            created_by=self.owner,
        )
        other_task = Task.objects.create(
            project=other_project,
            title='Other task',
            key='OTHER-1',
            created_by=self.owner,
        )

        response = self.client.post(
            f'/api/v1/tasks/{task.id}/dependencies/',
            {'depends_on_id': str(other_task.id)},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_subtask_and_list_subtasks(self):
        parent = Task.objects.create(
            project=self.project,
            title='Parent task',
            key='WEB-1',
            created_by=self.owner,
        )

        response = self.client.post(
            f'/api/v1/tasks/{parent.id}/subtasks/',
            {
                'title': 'Child task',
                'description': 'Child description',
                'priority': Task.Priority.HIGH,
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        child = Task.objects.get(pk=response.data['id'])
        self.assertEqual(response.data['parent_task'], str(parent.id))
        self.assertEqual(child.parent_task, parent)
        self.assertFalse(TaskDependency.objects.filter(
            task=child,
            depends_on=parent,
        ).exists())

        list_response = self.client.get(
            f'/api/v1/tasks/{parent.id}/subtasks/'
        )
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data['count'], 1)

    def test_deleting_parent_detaches_subtask(self):
        parent = Task.objects.create(
            project=self.project,
            title='Parent task',
            key='WEB-1',
            created_by=self.owner,
        )
        child = Task.objects.create(
            project=self.project,
            parent_task=parent,
            title='Child task',
            key='WEB-2',
            created_by=self.owner,
        )

        parent.delete()

        child.refresh_from_db()
        self.assertIsNone(child.parent_task)

    def test_move_task_updates_status_and_position(self):
        first = Task.objects.create(
            project=self.project,
            title='First task',
            key='WEB-1',
            position=0,
            created_by=self.owner,
        )
        second = Task.objects.create(
            project=self.project,
            title='Second task',
            key='WEB-2',
            position=1,
            created_by=self.owner,
        )
        third = Task.objects.create(
            project=self.project,
            title='Third task',
            key='WEB-3',
            position=2,
            created_by=self.owner,
        )

        response = self.client.post(
            f'/api/v1/tasks/{second.id}/move/',
            {'status': Task.Status.COMPLETED, 'position': 0},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], Task.Status.COMPLETED)
        self.assertEqual(response.data['position'], 0)
        first.refresh_from_db()
        third.refresh_from_db()
        self.assertEqual(first.position, 0)
        self.assertEqual(third.position, 1)
        self.assertTrue(TaskActivity.objects.filter(
            task=second,
            action='moved',
        ).exists())

    def test_non_manager_cannot_move_tasks(self):
        task = Task.objects.create(
            project=self.project,
            title='Move protected task',
            key='WEB-1',
            created_by=self.owner,
        )
        self.client.force_authenticate(user=self.member)

        response = self.client.post(
            f'/api/v1/tasks/{task.id}/move/',
            {'status': Task.Status.IN_PROGRESS, 'position': 0},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
