import uuid

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase


User = get_user_model()


class UserModelTests(TestCase):
    def test_create_user_with_uuid_and_timestamps(self):
        user = User.objects.create_user(
            email='member@example.com',
            username='member',
            password='test-password',
        )

        self.assertIsInstance(user.id, uuid.UUID)
        self.assertIsNotNone(user.created_at)
        self.assertIsNotNone(user.updated_at)
        self.assertTrue(user.check_password('test-password'))
        self.assertEqual(user.get_username(), 'member@example.com')

    def test_email_must_be_unique(self):
        User.objects.create_user(
            email='member@example.com',
            username='member',
            password='test-password',
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    email='member@example.com',
                    username='other-member',
                    password='test-password',
                )


class AuthenticationAPITests(APITestCase):
    def test_register_creates_user_and_returns_tokens(self):
        response = self.client.post(
            '/api/v1/auth/register/',
            {
                'email': 'member@example.com',
                'username': 'member',
                'password': 'Strong-test-password-123',
                'password_confirm': 'Strong-test-password-123',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['user']['email'], 'member@example.com')
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        user = User.objects.get(email='member@example.com')
        self.assertTrue(user.check_password('Strong-test-password-123'))

    def test_register_rejects_duplicate_email(self):
        User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
        )

        response = self.client.post(
            '/api/v1/auth/register/',
            {
                'email': 'member@example.com',
                'username': 'other-member',
                'password': 'Strong-test-password-123',
                'password_confirm': 'Strong-test-password-123',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_rejects_password_mismatch(self):
        response = self.client.post(
            '/api/v1/auth/register/',
            {
                'email': 'member@example.com',
                'username': 'member',
                'password': 'Strong-test-password-123',
                'password_confirm': 'Different-password-123',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_returns_tokens_and_user(self):
        User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
        )

        response = self.client.post(
            '/api/v1/auth/login/',
            {
                'email': 'member@example.com',
                'password': 'Strong-test-password-123',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['email'], 'member@example.com')
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_login_rejects_invalid_password(self):
        User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
        )

        response = self.client.post(
            '/api/v1/auth/login/',
            {
                'email': 'member@example.com',
                'password': 'incorrect-password',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
