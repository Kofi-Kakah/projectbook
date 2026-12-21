from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from rest_framework import status
from rest_framework.test import APITestCase

from apps.activity.models import Activity
from apps.notifications.models import Notification
from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project, ProjectMember
from apps.tasks.models import Task

from .models import Comment, CommentMention

User = get_user_model()


class CommentAPITests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email='comment-owner@example.com',
            username='comment-owner',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.member = User.objects.create_user(
            email='comment-member@example.com',
            username='comment-member',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.organization = Organization.objects.create(
            name='Comment Team',
            slug='comment-team',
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
            name='Comment project',
            key='COM',
            created_by=self.owner,
        )
        ProjectMember.objects.create(
            project=self.project,
            user=self.member,
            role=ProjectMember.Role.MEMBER,
        )
        self.task = Task.objects.create(
            project=self.project,
            title='Comment task',
            key='COM-1',
            created_by=self.owner,
        )
        self.client.force_authenticate(user=self.owner)

    def csrf_headers(self):
        response = self.client.get('/api/v1/auth/csrf/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return {
            'HTTP_X_CSRFTOKEN': self.client.cookies['csrftoken'].value,
        }

    def test_project_and_task_comments_are_created_and_listed(self):
        project_response = self.client.post(
            f'/api/v1/comments/projects/{self.project.id}/comments/',
            {'body': ' Project discussion '},
            format='json',
            **self.csrf_headers(),
        )
        task_response = self.client.post(
            f'/api/v1/comments/tasks/{self.task.id}/comments/',
            {'body': 'Task detail'},
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(project_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(task_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(project_response.data['body'], 'Project discussion')
        self.assertIsNone(project_response.data['task'])
        self.assertEqual(str(task_response.data['task']), str(self.task.id))
        self.assertTrue(Activity.objects.filter(
            target_type='comment',
            target_id=task_response.data['id'],
            action='comment_created',
        ).exists())
        self.assertTrue(Notification.objects.filter(
            recipient=self.member,
            event_type='comment_created',
            data__comment_id=project_response.data['id'],
        ).exists())

        project_list = self.client.get(
            f'/api/v1/comments/projects/{self.project.id}/comments/'
        )
        task_list = self.client.get(
            f'/api/v1/comments/tasks/{self.task.id}/comments/'
        )
        self.assertEqual(project_list.data['count'], 1)
        self.assertEqual(task_list.data['count'], 1)

    def test_mentions_are_stored_and_can_be_updated(self):
        response = self.client.post(
            f'/api/v1/comments/tasks/{self.task.id}/comments/',
            {
                'body': 'Please review this.',
                'mention_ids': [str(self.member.id)],
            },
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        comment = Comment.objects.get(pk=response.data['id'])
        self.assertTrue(
            CommentMention.objects.filter(
                comment=comment,
                user=self.member,
            ).exists()
        )
        self.assertTrue(Notification.objects.filter(
            recipient=self.member,
            organization=self.organization,
            event_type='comment_mention',
            data__comment_id=str(comment.id),
        ).exists())

        self.client.force_authenticate(user=self.owner)
        update_response = self.client.patch(
            f'/api/v1/comments/{comment.id}/',
            {'body': 'Updated note', 'mention_ids': []},
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.data['mentions'], [])

    def test_mentions_must_belong_to_and_access_the_project(self):
        outsider = User.objects.create_user(
            email='outsider@example.com',
            username='outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        response = self.client.post(
            f'/api/v1/comments/projects/{self.project.id}/comments/',
            {'body': 'Private mention', 'mention_ids': [str(outsider.id)]},
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_non_member_cannot_read_or_create_comments(self):
        outsider = User.objects.create_user(
            email='no-access@example.com',
            username='no-access',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=outsider)
        list_response = self.client.get(
            f'/api/v1/comments/projects/{self.project.id}/comments/'
        )
        create_response = self.client.post(
            f'/api/v1/comments/projects/{self.project.id}/comments/',
            {'body': 'Unauthorized'},
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(list_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(create_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_comment_author_can_edit_and_delete(self):
        self.client.force_authenticate(user=self.member)
        response = self.client.post(
            f'/api/v1/comments/tasks/{self.task.id}/comments/',
            {'body': 'Original'},
            format='json',
            **self.csrf_headers(),
        )
        comment_id = response.data['id']
        update_response = self.client.patch(
            f'/api/v1/comments/{comment_id}/',
            {'body': 'Edited'},
            format='json',
            **self.csrf_headers(),
        )
        delete_response = self.client.delete(
            f'/api/v1/comments/{comment_id}/',
            **self.csrf_headers(),
        )
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Comment.objects.filter(pk=comment_id).exists())

    def test_comment_task_must_belong_to_project(self):
        other_project = Project.objects.create(
            organization=self.organization,
            name='Other project',
            key='OTH',
            created_by=self.owner,
        )
        other_task = Task.objects.create(
            project=other_project,
            title='Other task',
            key='OTH-1',
            created_by=self.owner,
        )
        comment = Comment(
            project=self.project,
            task=other_task,
            author=self.owner,
            body='Mismatch',
        )
        with self.assertRaises(ValidationError):
            comment.full_clean()
