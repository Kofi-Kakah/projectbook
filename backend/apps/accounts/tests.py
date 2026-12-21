import uuid
from io import BytesIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .email_verification import create_verification_token
from .password_reset import create_password_reset_token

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
        self.assertFalse(user.email_verified)
        self.assertIsNone(user.email_verified_at)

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


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    REST_FRAMEWORK={
        **settings.REST_FRAMEWORK,
        'DEFAULT_THROTTLE_RATES': {
            **settings.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'],
            'auth': '1000/min',
        },
    },
)
class AuthenticationAPITests(APITestCase):
    def setUp(self):
        cache.clear()

    def csrf_headers(self):
        response = self.client.get('/api/v1/auth/csrf/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return {
            'HTTP_X_CSRFTOKEN': self.client.cookies['csrftoken'].value,
        }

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
        self.assertFalse(user.email_verified)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/verify-email?token=', mail.outbox[0].body)

    def test_register_is_not_blocked_by_a_stale_bearer_token(self):
        response = self.client.post(
            '/api/v1/auth/register/',
            {
                'email': 'stale-token@example.com',
                'username': 'stale-token-user',
                'password': 'Strong-test-password-123',
                'password_confirm': 'Strong-test-password-123',
            },
            format='json',
            HTTP_AUTHORIZATION='Bearer invalid-stale-token',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            User.objects.filter(email='stale-token@example.com').exists()
        )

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
            email_verified=True,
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

    def test_login_rejects_unverified_email(self):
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

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn(
            'Email verification is required.',
            str(response.data),
        )

    def test_verify_email_marks_user_verified(self):
        user = User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
        )
        token = create_verification_token(user)

        response = self.client.post(
            '/api/v1/auth/verify-email/',
            {'token': token},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['user']['email_verified'])
        user.refresh_from_db()
        self.assertTrue(user.email_verified)
        self.assertIsNotNone(user.email_verified_at)

    def test_verify_email_rejects_invalid_token(self):
        response = self.client.post(
            '/api/v1/auth/verify-email/',
            {'token': 'invalid-token'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_reset_request_sends_email_for_known_user(self):
        User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
        )

        response = self.client.post(
            '/api/v1/auth/password/reset/',
            {'email': 'member@example.com'},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/reset-password?token=', mail.outbox[0].body)

    def test_password_reset_request_does_not_reveal_unknown_user(self):
        response = self.client.post(
            '/api/v1/auth/password/reset/',
            {'email': 'unknown@example.com'},
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)
        self.assertIn('If an account exists', response.data['message'])

    def test_password_reset_confirm_changes_password_and_invalidates_token(self):
        user = User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
        )
        refresh = str(RefreshToken.for_user(user))
        token = create_password_reset_token(user)

        response = self.client.post(
            '/api/v1/auth/password/reset/confirm/',
            {
                'token': token,
                'password': 'New-strong-password-456',
                'password_confirm': 'New-strong-password-456',
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.check_password('New-strong-password-456'))

        refresh_response = self.client.post(
            '/api/v1/auth/token/refresh/',
            {'refresh': refresh},
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(
            refresh_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        reused_response = self.client.post(
            '/api/v1/auth/password/reset/confirm/',
            {
                'token': token,
                'password': 'Another-password-789',
                'password_confirm': 'Another-password-789',
            },
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(reused_response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_reset_confirm_rejects_invalid_token(self):
        response = self.client.post(
            '/api/v1/auth/password/reset/confirm/',
            {
                'token': 'invalid-token',
                'password': 'New-strong-password-456',
                'password_confirm': 'New-strong-password-456',
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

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


class AccountSettingsAPITests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email='member@example.com',
            username='member',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=self.user)

    def csrf_headers(self):
        response = self.client.get('/api/v1/auth/csrf/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return {
            'HTTP_X_CSRFTOKEN': self.client.cookies['csrftoken'].value,
        }

    def test_get_and_update_profile(self):
        response = self.client.get('/api/v1/users/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'member@example.com')

        response = self.client.patch(
            '/api/v1/users/me/',
            {
                'username': 'updated-member',
                'first_name': 'Updated',
                'last_name': 'Member',
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'updated-member')
        self.assertEqual(response.data['first_name'], 'Updated')

    def test_upload_profile_picture(self):
        image_data = BytesIO()
        Image.new('RGB', (10, 10), 'blue').save(
            image_data,
            format='PNG',
        )
        image_data.seek(0)

        upload = SimpleUploadedFile(
            'profile.png',
            image_data.getvalue(),
            content_type='image/png',
        )
        response = self.client.patch(
            '/api/v1/users/me/profile-picture/',
            {'profile_picture': upload},
            format='multipart',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data['profile_picture_url'])

    def test_change_password_revokes_refresh_token(self):
        refresh = str(RefreshToken.for_user(self.user))

        response = self.client.post(
            '/api/v1/users/me/password/',
            {
                'current_password': 'Strong-test-password-123',
                'password': 'New-strong-password-456',
                'password_confirm': 'New-strong-password-456',
            },
            format='json',
            **self.csrf_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('New-strong-password-456'))

        refresh_client = APIClient()
        csrf_response = refresh_client.get('/api/v1/auth/csrf/')
        self.assertEqual(csrf_response.status_code, status.HTTP_200_OK)
        refresh_response = refresh_client.post(
            '/api/v1/auth/token/refresh/',
            {'refresh': refresh},
            format='json',
            HTTP_X_CSRFTOKEN=refresh_client.cookies['csrftoken'].value,
        )
        self.assertEqual(
            refresh_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_delete_account_requires_password(self):
        response = self.client.delete(
            '/api/v1/users/me/',
            {'password': 'incorrect-password'},
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

        response = self.client.delete(
            '/api/v1/users/me/',
            {'password': 'Strong-test-password-123'},
            format='json',
            **self.csrf_headers(),
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
