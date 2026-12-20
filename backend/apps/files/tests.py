import io
import tempfile
import zipfile
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test.utils import override_settings
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from apps.activity.models import Activity
from apps.comments.models import Comment
from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project, ProjectMember
from apps.tasks.models import Task

from .models import (
    CommentAttachment,
    ProjectAttachment,
    StoredFile,
    TaskAttachment,
)
from .storage import (
    PrivateR2Storage,
    get_private_storage,
    store_uploaded_file,
)
from .validators import validate_upload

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


class LocalUploadValidationTests(TestCase):
    def make_png(self):
        image = Image.new('RGB', (2, 2), color='blue')
        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        return buffer.getvalue()

    def make_image(self, image_format):
        image = Image.new('RGB', (2, 2), color='blue')
        buffer = io.BytesIO()
        image.save(buffer, format=image_format)
        return buffer.getvalue()

    def make_zip(self, members=None):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            for name, content in (members or {'readme.txt': 'hello'}).items():
                archive.writestr(name, content)
        return buffer.getvalue()

    def test_image_validation_uses_content_signature_not_browser_mime(self):
        upload = SimpleUploadedFile(
            'photo.png',
            self.make_png(),
            content_type='application/octet-stream',
        )

        metadata = validate_upload(upload)

        self.assertEqual(metadata.mime_type, 'image/png')
        self.assertEqual(metadata.extension, 'png')
        self.assertEqual(upload.tell(), 0)

    def test_mismatched_content_and_extension_are_rejected(self):
        upload = SimpleUploadedFile('photo.png', b'%PDF-1.7 content')

        with self.assertRaises(ValidationError):
            validate_upload(upload)

    def test_jpeg_and_webp_signatures_are_verified(self):
        jpeg = SimpleUploadedFile('photo.jpg', self.make_image('JPEG'))
        webp = SimpleUploadedFile('photo.webp', self.make_image('WEBP'))

        self.assertEqual(validate_upload(jpeg).mime_type, 'image/jpeg')
        self.assertEqual(validate_upload(webp).mime_type, 'image/webp')

    def test_docx_requires_office_archive_members(self):
        valid_docx = self.make_zip({
            '[Content_Types].xml': '<Types/>',
            'word/document.xml': '<document/>',
        })
        self.assertEqual(
            validate_upload(SimpleUploadedFile('brief.docx', valid_docx)).mime_type,
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        )

        with self.assertRaises(ValidationError):
            validate_upload(SimpleUploadedFile('brief.docx', self.make_zip()))

    def test_xlsx_requires_workbook_archive_members(self):
        workbook = self.make_zip({
            '[Content_Types].xml': '<Types/>',
            'xl/workbook.xml': '<workbook/>',
        })

        self.assertEqual(
            validate_upload(SimpleUploadedFile('sheet.xlsx', workbook)).mime_type,
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )

    @override_settings(FILE_MAX_DOCUMENT_SIZE=4)
    def test_document_size_limit_is_enforced(self):
        with self.assertRaises(ValidationError):
            validate_upload(SimpleUploadedFile('notes.txt', b'five!'))

    def test_text_and_csv_must_be_utf8_text(self):
        csv_upload = SimpleUploadedFile('records.csv', b'name,score\nAda,10\n')
        self.assertEqual(validate_upload(csv_upload).mime_type, 'text/csv')

        with self.assertRaises(ValidationError):
            validate_upload(SimpleUploadedFile('records.csv', b'\xff\x00'))

    def test_unsupported_extension_and_empty_file_are_rejected(self):
        with self.assertRaises(ValidationError):
            validate_upload(SimpleUploadedFile('program.exe', b'MZ payload'))
        with self.assertRaises(ValidationError):
            validate_upload(SimpleUploadedFile('empty.txt', b''))

    def test_store_uses_private_random_organization_scoped_key(self):
        with (
            tempfile.TemporaryDirectory() as storage_root,
            override_settings(PRIVATE_FILE_STORAGE_ROOT=storage_root),
        ):
            upload = SimpleUploadedFile('photo.png', self.make_png())
            stored = store_uploaded_file(
                upload,
                'ef922e1c-fbca-4c43-9ee4-8b10a289dd30',
            )
            storage = get_private_storage()

            self.assertTrue(storage.exists(stored.storage_key))
            self.assertTrue(stored.storage_key.startswith(
                'ef922e1c-fbca-4c43-9ee4-8b10a289dd30/'
            ))
            self.assertNotIn('photo.png', stored.storage_key)
            with self.assertRaises(ValueError):
                storage.url(stored.storage_key)

    @override_settings(
        FILE_STORAGE_BACKEND='r2',
        AWS_ACCESS_KEY_ID='test-access-key',
        AWS_SECRET_ACCESS_KEY='test-secret-key',
        AWS_STORAGE_BUCKET_NAME='private-files',
        AWS_S3_ENDPOINT_URL='https://account.r2.cloudflarestorage.com',
        AWS_S3_REGION_NAME='auto',
    )
    def test_r2_storage_is_private_and_uses_the_configured_endpoint(self):
        storage = get_private_storage()

        self.assertIsInstance(storage, PrivateR2Storage)
        self.assertEqual(storage.bucket_name, 'private-files')
        self.assertEqual(
            storage.endpoint_url,
            'https://account.r2.cloudflarestorage.com',
        )
        self.assertTrue(storage.querystring_auth)
        with self.assertRaises(ValueError):
            storage.url('organization/file.pdf')

    @override_settings(
        FILE_STORAGE_BACKEND='r2',
        AWS_ACCESS_KEY_ID='test-access-key',
        AWS_SECRET_ACCESS_KEY='test-secret-key',
        AWS_STORAGE_BUCKET_NAME='private-files',
        AWS_S3_ENDPOINT_URL='https://account.r2.cloudflarestorage.com',
        AWS_S3_REGION_NAME='auto',
    )
    def test_r2_download_url_is_signed_with_private_response_headers(self):
        storage = get_private_storage()
        s3_storage_class = PrivateR2Storage.__mro__[1]
        with patch.object(
            s3_storage_class,
            'url',
            return_value='https://signed.example/file',
        ) as url_mock:
            url = storage.signed_download_url(
                'org/key.pdf',
                'Quarterly report.pdf',
                'application/pdf',
            )

        self.assertEqual(url, 'https://signed.example/file')
        self.assertEqual(url_mock.call_args.kwargs['expire'], 300)
        self.assertEqual(
            url_mock.call_args.kwargs['parameters']['ResponseContentType'],
            'application/pdf',
        )


class FileUploadAPITests(APITestCase):
    def setUp(self):
        self.storage_root = tempfile.TemporaryDirectory()
        self.storage_override = override_settings(
            PRIVATE_FILE_STORAGE_ROOT=self.storage_root.name,
        )
        self.storage_override.enable()
        self.addCleanup(self.storage_override.disable)
        self.addCleanup(self.storage_root.cleanup)

        self.owner = User.objects.create_user(
            email='upload-owner@example.com',
            username='upload-owner',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.organization = Organization.objects.create(
            name='Upload Team',
            slug='upload-team',
            owner=self.owner,
        )
        OrganizationMember.objects.create(
            organization=self.organization,
            user=self.owner,
            role=OrganizationMember.Role.OWNER,
        )
        self.project = Project.objects.create(
            organization=self.organization,
            name='Upload project',
            key='UPL',
            created_by=self.owner,
        )
        self.task = Task.objects.create(
            project=self.project,
            title='Upload task',
            key='UPL-1',
            created_by=self.owner,
        )
        self.client.force_authenticate(user=self.owner)

    def csrf_headers(self):
        response = self.client.get('/api/v1/auth/csrf/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return {
            'HTTP_X_CSRFTOKEN': self.client.cookies['csrftoken'].value,
        }

    def make_png(self):
        image = Image.new('RGB', (2, 2), color='green')
        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        return buffer.getvalue()

    def create_file(self, *, name, extension, uploader=None, deleted_at=None):
        return StoredFile.objects.create(
            organization=self.organization,
            uploaded_by=uploader or self.owner,
            original_filename=name,
            display_filename=name,
            storage_key=f'{self.organization.id}/{name}',
            file_size=1024,
            mime_type={
                'png': 'image/png',
                'pdf': 'application/pdf',
            }.get(extension, 'text/plain'),
            extension=extension,
            deleted_at=deleted_at,
        )

    def create_backed_file(
        self,
        *,
        name,
        extension,
        content,
        mime_type,
    ):
        stored_file = self.create_file(name=name, extension=extension)
        stored_file.mime_type = mime_type
        stored_file.file_size = len(content)
        stored_file.save(update_fields=('mime_type', 'file_size', 'updated_at'))
        get_private_storage().save(
            stored_file.storage_key,
            ContentFile(content),
        )
        return stored_file

    def create_member(self):
        member = User.objects.create_user(
            email='file-member@example.com',
            username='file-member',
            password='Strong-test-password-123',
            email_verified=True,
        )
        OrganizationMember.objects.create(
            organization=self.organization,
            user=member,
            role=OrganizationMember.Role.MEMBER,
        )
        return member

    def test_member_can_upload_file_and_receive_safe_metadata(self):
        response = self.client.post(
            '/api/v1/files/upload/',
            {
                'organization_id': str(self.organization.id),
                'file': SimpleUploadedFile(
                    'brief.png',
                    self.make_png(),
                    content_type='application/octet-stream',
                ),
                'display_filename': 'Project brief.png',
            },
            format='multipart',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        stored_file = StoredFile.objects.get(pk=response.data['id'])
        self.assertEqual(stored_file.organization, self.organization)
        self.assertEqual(stored_file.uploaded_by, self.owner)
        self.assertEqual(stored_file.original_filename, 'brief.png')
        self.assertEqual(stored_file.display_filename, 'Project brief.png')
        self.assertEqual(stored_file.mime_type, 'image/png')
        self.assertNotIn('storage_key', response.data)
        self.assertTrue(get_private_storage().exists(stored_file.storage_key))
        self.assertTrue(Activity.objects.filter(
            organization=self.organization,
            target_type='file',
            target_id=stored_file.id,
            action='file_uploaded',
        ).exists())

    def test_non_member_cannot_upload_to_an_organization(self):
        outsider = User.objects.create_user(
            email='upload-outsider@example.com',
            username='upload-outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=outsider)

        response = self.client.post(
            '/api/v1/files/upload/',
            {
                'organization_id': str(self.organization.id),
                'file': SimpleUploadedFile('brief.png', self.make_png()),
            },
            format='multipart',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(StoredFile.objects.exists())

    def test_invalid_file_is_rejected_before_storage_or_metadata_creation(self):
        response = self.client.post(
            '/api/v1/files/upload/',
            {
                'organization_id': str(self.organization.id),
                'file': SimpleUploadedFile('spoof.png', b'%PDF-1.7'),
            },
            format='multipart',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(StoredFile.objects.exists())
        self.assertEqual(get_private_storage().listdir(''), ([], []))

    def test_member_can_list_active_files_with_filters(self):
        self.create_file(name='design.pdf', extension='pdf')
        self.create_file(name='brief.png', extension='png')
        self.create_file(name='deleted.pdf', extension='pdf', deleted_at=timezone.now())

        response = self.client.get(
            '/api/v1/files/',
            {
                'organization_id': str(self.organization.id),
                'search': 'design',
                'mime_type': 'application/pdf',
                'extension': 'pdf',
                'uploaded_by': str(self.owner.id),
                'ordering': 'display_filename',
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['original_filename'], 'design.pdf')
        self.assertNotIn('storage_key', response.data['results'][0])

    def test_non_member_cannot_list_or_retrieve_organization_files(self):
        stored_file = self.create_file(name='design.pdf', extension='pdf')
        outsider = User.objects.create_user(
            email='listing-outsider@example.com',
            username='listing-outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=outsider)

        list_response = self.client.get(
            '/api/v1/files/',
            {'organization_id': str(self.organization.id)},
        )
        detail_response = self.client.get(
            f'/api/v1/files/{stored_file.id}/',
        )
        download_response = self.client.get(
            f'/api/v1/files/{stored_file.id}/download/',
        )
        preview_response = self.client.get(
            f'/api/v1/files/{stored_file.id}/preview/',
        )

        self.assertEqual(list_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(detail_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(download_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(preview_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_file_detail_returns_metadata_and_hides_deleted_files(self):
        stored_file = self.create_file(name='design.pdf', extension='pdf')

        response = self.client.get(f'/api/v1/files/{stored_file.id}/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], str(stored_file.id))
        self.assertNotIn('storage_key', response.data)

        stored_file.deleted_at = timezone.now()
        stored_file.save(update_fields=('deleted_at', 'updated_at'))
        deleted_response = self.client.get(f'/api/v1/files/{stored_file.id}/')
        self.assertEqual(deleted_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_file_list_requires_valid_organization_id(self):
        response = self.client.get('/api/v1/files/')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_member_can_download_file_as_attachment(self):
        stored_file = self.create_backed_file(
            name='brief.pdf',
            extension='pdf',
            content=b'%PDF-1.7 private content',
            mime_type='application/pdf',
        )

        response = self.client.get(
            f'/api/v1/files/{stored_file.id}/download/'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('attachment;', response['Content-Disposition'])
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertEqual(response['Cache-Control'], 'private, no-store')
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(b''.join(response.streaming_content), b'%PDF-1.7 private content')

    def test_supported_file_can_be_previewed_inline(self):
        stored_file = self.create_backed_file(
            name='brief.pdf',
            extension='pdf',
            content=b'%PDF-1.7 preview content',
            mime_type='application/pdf',
        )

        response = self.client.get(
            f'/api/v1/files/{stored_file.id}/preview/'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('inline;', response['Content-Disposition'])
        self.assertEqual(response['Content-Security-Policy'], 'sandbox')
        self.assertEqual(b''.join(response.streaming_content), b'%PDF-1.7 preview content')

    def test_unsupported_file_preview_returns_415(self):
        stored_file = self.create_file(name='notes.txt', extension='txt')

        response = self.client.get(
            f'/api/v1/files/{stored_file.id}/preview/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        )

    def test_missing_storage_object_returns_404(self):
        stored_file = self.create_file(name='missing.pdf', extension='pdf')

        response = self.client.get(
            f'/api/v1/files/{stored_file.id}/download/'
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_owner_can_rename_without_changing_original_filename_or_key(self):
        stored_file = self.create_backed_file(
            name='brief.pdf',
            extension='pdf',
            content=b'%PDF-1.7 content',
            mime_type='application/pdf',
        )
        storage_key = stored_file.storage_key

        response = self.client.patch(
            f'/api/v1/files/{stored_file.id}/',
            {'display_filename': '  Final brief.pdf  '},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        stored_file.refresh_from_db()
        self.assertEqual(stored_file.display_filename, 'Final brief.pdf')
        self.assertEqual(stored_file.original_filename, 'brief.pdf')
        self.assertEqual(stored_file.storage_key, storage_key)
        self.assertTrue(get_private_storage().exists(storage_key))

    def test_uploader_can_rename_file(self):
        member = self.create_member()
        stored_file = self.create_file(
            name='member.txt',
            extension='txt',
            uploader=member,
        )
        self.client.force_authenticate(user=member)

        response = self.client.patch(
            f'/api/v1/files/{stored_file.id}/',
            {'display_filename': 'Renamed.txt'},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['display_filename'], 'Renamed.txt')

    def test_other_member_cannot_rename_or_delete_file(self):
        member = self.create_member()
        stored_file = self.create_file(name='brief.pdf', extension='pdf')
        self.client.force_authenticate(user=member)

        rename_response = self.client.patch(
            f'/api/v1/files/{stored_file.id}/',
            {'display_filename': 'Unauthorized.pdf'},
            format='json',
            **self.csrf_headers(),
        )
        delete_response = self.client.delete(
            f'/api/v1/files/{stored_file.id}/',
            **self.csrf_headers(),
        )

        self.assertEqual(rename_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(delete_response.status_code, status.HTTP_403_FORBIDDEN)
        stored_file.refresh_from_db()
        self.assertEqual(stored_file.display_filename, 'brief.pdf')
        self.assertIsNone(stored_file.deleted_at)

    def test_delete_soft_deletes_metadata_and_preserves_storage_object(self):
        stored_file = self.create_backed_file(
            name='brief.pdf',
            extension='pdf',
            content=b'%PDF-1.7 content',
            mime_type='application/pdf',
        )
        storage_key = stored_file.storage_key

        response = self.client.delete(
            f'/api/v1/files/{stored_file.id}/',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        stored_file.refresh_from_db()
        self.assertTrue(stored_file.is_deleted)
        self.assertTrue(get_private_storage().exists(storage_key))
        self.assertEqual(
            self.client.get(f'/api/v1/files/{stored_file.id}/').status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.get(
                f'/api/v1/files/{stored_file.id}/download/'
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_r2_download_uses_a_short_lived_signed_url(self):
        stored_file = self.create_file(
            name='signed-brief.pdf',
            extension='pdf',
        )
        storage = Mock()
        storage.exists.return_value = True
        storage.signed_download_url.return_value = (
            'https://private.example/signed-object'
        )

        with patch(
            'apps.files.views.get_private_storage',
            return_value=storage,
        ):
            response = self.client.get(
                f'/api/v1/files/{stored_file.id}/download/'
            )

        self.assertEqual(response.status_code, status.HTTP_302_FOUND)
        self.assertEqual(
            response['Location'],
            'https://private.example/signed-object',
        )
        self.assertEqual(response['Cache-Control'], 'private, no-store')
        storage.signed_download_url.assert_called_once_with(
            stored_file.storage_key,
            stored_file.display_filename,
            stored_file.mime_type,
        )

    def test_project_attachment_can_be_created_listed_and_removed(self):
        stored_file = self.create_file(name='project.pdf', extension='pdf')

        create_response = self.client.post(
            f'/api/v1/projects/{self.project.id}/attachments/',
            {'file_id': str(stored_file.id)},
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            create_response.data['file']['id'],
            str(stored_file.id),
        )

        list_response = self.client.get(
            f'/api/v1/projects/{self.project.id}/attachments/'
        )
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data['count'], 1)

        attachment_id = create_response.data['id']
        delete_response = self.client.delete(
            f'/api/v1/projects/{self.project.id}/attachments/{attachment_id}/',
            **self.csrf_headers(),
        )
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(StoredFile.objects.filter(pk=stored_file.id).exists())

    def test_task_attachment_can_be_created_and_listed(self):
        stored_file = self.create_file(name='task.png', extension='png')

        create_response = self.client.post(
            f'/api/v1/tasks/{self.task.id}/attachments/',
            {'file_id': str(stored_file.id)},
            format='json',
            **self.csrf_headers(),
        )
        list_response = self.client.get(
            f'/api/v1/tasks/{self.task.id}/attachments/'
        )

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data['count'], 1)
        self.assertEqual(
            list_response.data['results'][0]['file']['id'],
            str(stored_file.id),
        )
        self.assertTrue(Activity.objects.filter(
            organization=self.organization,
            project=self.project,
            task=self.task,
            action='attachment_added',
        ).exists())

    def test_duplicate_and_deleted_files_cannot_be_attached(self):
        stored_file = self.create_file(name='same.pdf', extension='pdf')
        endpoint = f'/api/v1/tasks/{self.task.id}/attachments/'
        first_response = self.client.post(
            endpoint,
            {'file_id': str(stored_file.id)},
            format='json',
            **self.csrf_headers(),
        )
        duplicate_response = self.client.post(
            endpoint,
            {'file_id': str(stored_file.id)},
            format='json',
            **self.csrf_headers(),
        )

        deleted_file = self.create_file(
            name='deleted.pdf',
            extension='pdf',
            deleted_at=timezone.now(),
        )
        deleted_response = self.client.post(
            endpoint,
            {'file_id': str(deleted_file.id)},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(duplicate_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(deleted_response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_attachment_file_must_belong_to_resource_organization(self):
        other_owner = User.objects.create_user(
            email='other-file-owner@example.com',
            username='other-file-owner',
            password='Strong-test-password-123',
            email_verified=True,
        )
        other_organization = Organization.objects.create(
            name='Other upload team',
            slug='other-upload-team',
            owner=other_owner,
        )
        other_file = StoredFile.objects.create(
            organization=other_organization,
            uploaded_by=other_owner,
            original_filename='other.pdf',
            display_filename='other.pdf',
            storage_key=f'{other_organization.id}/other.pdf',
            file_size=1024,
            mime_type='application/pdf',
            extension='pdf',
        )

        response = self.client.post(
            f'/api/v1/projects/{self.project.id}/attachments/',
            {'file_id': str(other_file.id)},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_regular_project_member_cannot_change_attachments(self):
        member = self.create_member()
        ProjectMember.objects.create(
            project=self.project,
            user=member,
            role=ProjectMember.Role.MEMBER,
        )
        stored_file = self.create_file(name='member-attach.pdf', extension='pdf')
        self.client.force_authenticate(user=member)

        response = self.client.post(
            f'/api/v1/projects/{self.project.id}/attachments/',
            {'file_id': str(stored_file.id)},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_comment_attachment_can_be_created_listed_and_removed(self):
        comment = Comment.objects.create(
            project=self.project,
            task=self.task,
            author=self.owner,
            body='Attachment discussion',
        )
        stored_file = self.create_file(
            name='comment-reference.pdf',
            extension='pdf',
        )
        endpoint = f'/api/v1/comments/{comment.id}/attachments/'

        create_response = self.client.post(
            endpoint,
            {'file_id': str(stored_file.id)},
            format='json',
            **self.csrf_headers(),
        )
        list_response = self.client.get(endpoint)

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data['count'], 1)
        self.assertEqual(
            list_response.data['results'][0]['file']['id'],
            str(stored_file.id),
        )

        delete_response = self.client.delete(
            f'{endpoint}{create_response.data["id"]}/',
            **self.csrf_headers(),
        )
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(StoredFile.objects.filter(pk=stored_file.id).exists())

    def test_comment_attachment_rejects_cross_organization_file(self):
        comment = Comment.objects.create(
            project=self.project,
            task=self.task,
            author=self.owner,
            body='Attachment discussion',
        )
        outsider = User.objects.create_user(
            email='attachment-outsider@example.com',
            username='attachment-outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        other_organization = Organization.objects.create(
            name='Other attachment organization',
            slug='other-attachment-organization',
            owner=outsider,
        )
        foreign_file = StoredFile.objects.create(
            organization=other_organization,
            uploaded_by=outsider,
            original_filename='foreign.pdf',
            display_filename='foreign.pdf',
            storage_key=f'{other_organization.id}/foreign.pdf',
            file_size=1024,
            mime_type='application/pdf',
            extension='pdf',
        )
        response = self.client.post(
            f'/api/v1/comments/{comment.id}/attachments/',
            {'file_id': str(foreign_file.id)},
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
