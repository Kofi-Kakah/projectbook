import uuid

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase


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

# Create your tests here.
