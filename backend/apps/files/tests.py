from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project
from apps.tasks.models import Task

from .models import (
    CommentAttachment,
    ProjectAttachment,
    StoredFile,
    TaskAttachment,
)

User = get_user_model()


class FileMetadataModelTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email='owner@example.com',
            username='owner',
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
        self.project = Project.objects.create(
            organization=self.organization,
            name='Website Redesign',
            key='WEB',
            created_by=self.owner,
        )
        self.task = Task.objects.create(
            project=self.project,
            title='Design homepage',
            key='WEB-1',
            created_by=self.owner,
        )
        self.file = StoredFile.objects.create(
            organization=self.organization,
            uploaded_by=self.owner,
            original_filename='homepage.pdf',
            display_filename='Homepage brief.pdf',
            storage_key='org/product-team/uuid/homepage.pdf',
            file_size=1024,
            mime_type='application/pdf',
            extension='pdf',
        )

    def test_stored_file_has_uuid_and_metadata(self):
        self.assertIsNotNone(self.file.id)
        self.assertEqual(self.file.file_size, 1024)
        self.assertFalse(self.file.is_deleted)

    def test_file_can_be_attached_to_multiple_resources(self):
        task_attachment = TaskAttachment.objects.create(
            task=self.task,
            file=self.file,
            added_by=self.owner,
        )
        project_attachment = ProjectAttachment.objects.create(
            project=self.project,
            file=self.file,
            added_by=self.owner,
        )

        task_attachment.delete()

        self.file.refresh_from_db()
        self.assertFalse(self.file.is_deleted)
        self.assertTrue(ProjectAttachment.objects.filter(
            pk=project_attachment.pk,
        ).exists())

    def test_cross_organization_attachment_fails_validation(self):
        other_owner = User.objects.create_user(
            email='other@example.com',
            username='other',
            password='Strong-test-password-123',
            email_verified=True,
        )
        other_organization = Organization.objects.create(
            name='Other Team',
            slug='other-team',
            owner=other_owner,
        )
        other_project = Project.objects.create(
            organization=other_organization,
            name='Other project',
            key='OTHER',
            created_by=other_owner,
        )
        attachment = ProjectAttachment(
            project=other_project,
            file=self.file,
            added_by=other_owner,
        )

        with self.assertRaises(ValidationError):
            attachment.full_clean()

    def test_uploader_must_belong_to_file_organization(self):
        outsider = User.objects.create_user(
            email='outsider@example.com',
            username='outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        file = StoredFile(
            organization=self.organization,
            uploaded_by=outsider,
            original_filename='private.txt',
            display_filename='private.txt',
            storage_key='org/product-team/uuid/private.txt',
        )

        with self.assertRaises(ValidationError):
            file.full_clean()

    def test_comment_attachment_rejects_non_comment_content_type(self):
        task_type = ContentType.objects.get_for_model(Task)
        attachment = CommentAttachment(
            content_type=task_type,
            object_id=self.task.id,
            file=self.file,
        )

        with self.assertRaises(ValidationError):
            attachment.full_clean()
