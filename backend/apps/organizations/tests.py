import uuid

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Organization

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
