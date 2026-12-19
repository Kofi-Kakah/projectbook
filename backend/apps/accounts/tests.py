import uuid

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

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

    def test_refresh_rotates_cookie_and_blacklists_old_token(self):
        user = User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
        )
        refresh = str(RefreshToken.for_user(user))
        csrf_response = self.client.get('/api/v1/auth/csrf/')
        self.assertEqual(csrf_response.status_code, status.HTTP_200_OK)
        self.client.cookies['refresh_token'] = refresh

        response = self.client.post(
            '/api/v1/auth/token/refresh/',
            {},
            format='json',
            HTTP_X_CSRFTOKEN=self.client.cookies['csrftoken'].value,
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertNotEqual(response.data['refresh'], refresh)
        self.assertIn('refresh_token=', response.cookies['refresh_token'].output())

        old_response = self.client.post(
            '/api/v1/auth/token/refresh/',
            {'refresh': refresh},
            format='json',
            HTTP_X_CSRFTOKEN=self.client.cookies['csrftoken'].value,
        )
        self.assertEqual(old_response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_rejects_missing_csrf_token(self):
        user = User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
        )
        refresh = str(RefreshToken.for_user(user))
        self.client.cookies['refresh_token'] = refresh

        response = self.client.post(
            '/api/v1/auth/token/refresh/',
            {},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_logout_blacklists_cookie_and_clears_cookie(self):
        user = User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
        )
        refresh = str(RefreshToken.for_user(user))
        csrf_response = self.client.get('/api/v1/auth/csrf/')
        self.assertEqual(csrf_response.status_code, status.HTTP_200_OK)
        self.client.cookies['refresh_token'] = refresh

        response = self.client.post(
            '/api/v1/auth/logout/',
            {},
            format='json',
            HTTP_X_CSRFTOKEN=self.client.cookies['csrftoken'].value,
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.cookies['refresh_token']['max-age'], 0)

        refresh_response = self.client.post(
            '/api/v1/auth/token/refresh/',
            {'refresh': refresh},
            format='json',
            HTTP_X_CSRFTOKEN=self.client.cookies['csrftoken'].value,
        )
        self.assertEqual(
            refresh_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
