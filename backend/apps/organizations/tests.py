import uuid
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Organization, OrganizationMember

User = get_user_model()


class OrganizationCreationAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='owner@example.com',
            username='owner',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=self.user)

    def test_create_organization_sets_owner_and_slug(self):
        response = self.client.post(
            '/api/v1/organizations/',
            {
                'name': 'Product Team',
                'description': 'Platform planning and delivery',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'Product Team')
        self.assertEqual(response.data['slug'], 'product-team')
        self.assertEqual(response.data['owner'], self.user.id)
        organization = Organization.objects.get(pk=response.data['id'])
        self.assertIsInstance(organization.id, uuid.UUID)
        self.assertEqual(organization.owner, self.user)
        owner_membership = OrganizationMember.objects.get(
            organization=organization,
            user=self.user,
        )
        self.assertEqual(owner_membership.role, OrganizationMember.Role.OWNER)

    def test_create_organization_generates_unique_slug(self):
        Organization.objects.create(
            name='Product Team',
            slug='product-team',
            owner=self.user,
        )

        response = self.client.post(
            '/api/v1/organizations/',
            {'name': 'Product Team'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['slug'], 'product-team-2')

    def test_create_organization_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(
            '/api/v1/organizations/',
            {'name': 'Product Team'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_organization_requires_name(self):
        response = self.client.post(
            '/api/v1/organizations/',
            {'description': 'Missing name'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_owner_cannot_delete_account_with_owned_organization(self):
        Organization.objects.create(
            name='Product Team',
            slug='product-team',
            owner=self.user,
        )
        csrf_response = self.client.get('/api/v1/auth/csrf/')
        self.assertEqual(csrf_response.status_code, status.HTTP_200_OK)

        response = self.client.delete(
            '/api/v1/users/me/',
            {'password': 'Strong-test-password-123'},
            format='json',
            HTTP_X_CSRFTOKEN=self.client.cookies['csrftoken'].value,
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())


class OrganizationMembershipAPITests(APITestCase):
    def setUp(self):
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
        self.client.force_authenticate(user=self.owner)

    def test_member_can_list_organization_members(self):
        OrganizationMember.objects.create(
            organization=self.organization,
            user=self.member,
            role=OrganizationMember.Role.MEMBER,
        )

        response = self.client.get(
            f'/api/v1/organizations/{self.organization.id}/members/'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
        self.assertEqual(len(response.data['results']), 2)

    def test_non_member_cannot_list_members(self):
        outsider = User.objects.create_user(
            email='outsider@example.com',
            username='outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=outsider)

        response = self.client.get(
            f'/api/v1/organizations/{self.organization.id}/members/'
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_owner_can_add_existing_user(self):
        response = self.client.post(
            f'/api/v1/organizations/{self.organization.id}/members/',
            {
                'email': 'member@example.com',
                'role': OrganizationMember.Role.PROJECT_MANAGER,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['role'], 'project_manager')
        self.assertTrue(OrganizationMember.objects.filter(
            organization=self.organization,
            user=self.member,
            role=OrganizationMember.Role.PROJECT_MANAGER,
        ).exists())

    def test_member_cannot_add_member(self):
        OrganizationMember.objects.create(
            organization=self.organization,
            user=self.member,
            role=OrganizationMember.Role.MEMBER,
        )
        another_user = User.objects.create_user(
            email='another@example.com',
            username='another',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=self.member)

        response = self.client.post(
            f'/api/v1/organizations/{self.organization.id}/members/',
            {
                'email': another_user.email,
                'role': OrganizationMember.Role.MEMBER,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_update_member_role(self):
        membership = OrganizationMember.objects.create(
            organization=self.organization,
            user=self.member,
            role=OrganizationMember.Role.MEMBER,
        )

        response = self.client.patch(
            (
                f'/api/v1/organizations/{self.organization.id}/members/'
                f'{self.member.id}/'
            ),
            {'role': OrganizationMember.Role.ADMIN},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        membership.refresh_from_db()
        self.assertEqual(membership.role, OrganizationMember.Role.ADMIN)

    def test_owner_can_remove_member(self):
        OrganizationMember.objects.create(
            organization=self.organization,
            user=self.member,
            role=OrganizationMember.Role.MEMBER,
        )

        response = self.client.delete(
            (
                f'/api/v1/organizations/{self.organization.id}/members/'
                f'{self.member.id}/'
            )
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(OrganizationMember.objects.filter(
            organization=self.organization,
            user=self.member,
        ).exists())

    def test_owner_cannot_remove_self(self):
        response = self.client.delete(
            (
                f'/api/v1/organizations/{self.organization.id}/members/'
                f'{self.owner.id}/'
            )
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_transfer_ownership(self):
        target_membership = OrganizationMember.objects.create(
            organization=self.organization,
            user=self.member,
            role=OrganizationMember.Role.MEMBER,
        )

        response = self.client.post(
            (
                f'/api/v1/organizations/{self.organization.id}/'
                'transfer-ownership/'
            ),
            {'user_id': str(self.member.id)},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.organization.refresh_from_db()
        target_membership.refresh_from_db()
        owner_membership = OrganizationMember.objects.get(
            organization=self.organization,
            user=self.owner,
        )
        self.assertEqual(self.organization.owner, self.member)
        self.assertEqual(
            target_membership.role,
            OrganizationMember.Role.OWNER,
        )
        self.assertEqual(
            owner_membership.role,
            OrganizationMember.Role.ADMIN,
        )


class OrganizationSettingsAPITests(APITestCase):
    def setUp(self):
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

    def test_owner_can_update_organization_settings(self):
        response = self.client.patch(
            f'/api/v1/organizations/{self.organization.id}/',
            {
                'name': 'Updated Team',
                'description': 'Updated description',
                'website': 'https://example.com',
                'timezone': 'America/New_York',
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Team')
        self.assertEqual(response.data['website'], 'https://example.com')
        self.assertEqual(response.data['timezone'], 'America/New_York')

    def test_regular_member_cannot_update_settings(self):
        self.client.force_authenticate(user=self.member)
        response = self.client.patch(
            f'/api/v1/organizations/{self.organization.id}/',
            {'name': 'Not Allowed'},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_non_member_cannot_get_settings(self):
        outsider = User.objects.create_user(
            email='outsider@example.com',
            username='outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=outsider)

        response = self.client.get(
            f'/api/v1/organizations/{self.organization.id}/'
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_owner_can_upload_logo(self):
        image_data = BytesIO()
        Image.new('RGB', (10, 10), 'blue').save(
            image_data,
            format='PNG',
        )
        image_data.seek(0)
        upload = SimpleUploadedFile(
            'logo.png',
            image_data.getvalue(),
            content_type='image/png',
        )

        response = self.client.patch(
            f'/api/v1/organizations/{self.organization.id}/logo/',
            {'logo': upload},
            format='multipart',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data['logo_url'])

    def test_settings_list_only_includes_user_organizations(self):
        other_organization = Organization.objects.create(
            name='Other Team',
            slug='other-team',
            owner=self.member,
        )
        OrganizationMember.objects.create(
            organization=other_organization,
            user=self.owner,
            role=OrganizationMember.Role.MEMBER,
        )
        hidden_organization = Organization.objects.create(
            name='Hidden Team',
            slug='hidden-team',
            owner=self.member,
        )

        response = self.client.get('/api/v1/organizations/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = {
            item['id']
            for item in response.data['results']
        }
        self.assertIn(str(self.organization.id), ids)
        self.assertIn(str(other_organization.id), ids)
        self.assertNotIn(str(hidden_organization.id), ids)

    def test_invalid_timezone_is_rejected(self):
        response = self.client.patch(
            f'/api/v1/organizations/{self.organization.id}/',
            {'timezone': 'Not/A_Timezone'},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
