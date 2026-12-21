from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.notifications.models import Notification
from apps.organizations.models import Organization, OrganizationMember

from .models import OrganizationInvitation
from .services import create_invitation_token, hash_invitation_token

User = get_user_model()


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
class OrganizationInvitationAPITests(APITestCase):
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user(
            email='owner@example.com',
            username='owner',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.invited = User.objects.create_user(
            email='invited@example.com',
            username='invited',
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

    def test_owner_can_create_invitation_and_email_is_sent(self):
        response = self.client.post(
            (
                f'/api/v1/organizations/{self.organization.id}/'
                'invitations/'
            ),
            {
                'email': 'invited@example.com',
                'role': OrganizationMember.Role.MEMBER,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'pending')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/invitations/accept?token=', mail.outbox[0].body)
        self.assertTrue(Notification.objects.filter(
            organization=self.organization,
            recipient=self.invited,
            event_type='organization_invitation',
        ).exists())

    def test_existing_member_cannot_be_invited(self):
        OrganizationMember.objects.create(
            organization=self.organization,
            user=self.invited,
            role=OrganizationMember.Role.MEMBER,
        )

        response = self.client.post(
            (
                f'/api/v1/organizations/{self.organization.id}/'
                'invitations/'
            ),
            {
                'email': self.invited.email,
                'role': OrganizationMember.Role.MEMBER,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invited_user_can_accept_invitation(self):
        token = create_invitation_token()
        invitation = OrganizationInvitation.objects.create(
            organization=self.organization,
            invited_by=self.owner,
            email=self.invited.email,
            role=OrganizationMember.Role.MEMBER,
            token_hash=hash_invitation_token(token),
            expires_at=timezone.now() + timedelta(days=1),
        )
        self.client.force_authenticate(user=self.invited)

        response = self.client.post(
            '/api/v1/invitations/accept/',
            {'token': token},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        invitation.refresh_from_db()
        self.assertEqual(
            invitation.status,
            OrganizationInvitation.Status.ACCEPTED,
        )
        self.assertTrue(OrganizationMember.objects.filter(
            organization=self.organization,
            user=self.invited,
            role=OrganizationMember.Role.MEMBER,
        ).exists())

    def test_invitation_rejects_different_user_email(self):
        token = create_invitation_token()
        OrganizationInvitation.objects.create(
            organization=self.organization,
            invited_by=self.owner,
            email='another@example.com',
            role=OrganizationMember.Role.MEMBER,
            token_hash=hash_invitation_token(token),
            expires_at=timezone.now() + timedelta(days=1),
        )
        self.client.force_authenticate(user=self.invited)

        response = self.client.post(
            '/api/v1/invitations/accept/',
            {'token': token},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invited_user_can_reject_invitation(self):
        token = create_invitation_token()
        invitation = OrganizationInvitation.objects.create(
            organization=self.organization,
            invited_by=self.owner,
            email=self.invited.email,
            role=OrganizationMember.Role.MEMBER,
            token_hash=hash_invitation_token(token),
            expires_at=timezone.now() + timedelta(days=1),
        )
        self.client.force_authenticate(user=self.invited)

        response = self.client.post(
            '/api/v1/invitations/reject/',
            {'token': token},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        invitation.refresh_from_db()
        self.assertEqual(
            invitation.status,
            OrganizationInvitation.Status.REJECTED,
        )

    def test_owner_can_revoke_invitation(self):
        token = create_invitation_token()
        invitation = OrganizationInvitation.objects.create(
            organization=self.organization,
            invited_by=self.owner,
            email=self.invited.email,
            role=OrganizationMember.Role.MEMBER,
            token_hash=hash_invitation_token(token),
            expires_at=timezone.now() + timedelta(days=1),
        )

        response = self.client.post(
            f'/api/v1/organizations/{self.organization.id}/'
            f'invitations/{invitation.id}/revoke/'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        invitation.refresh_from_db()
        self.assertEqual(
            invitation.status,
            OrganizationInvitation.Status.REVOKED,
        )

    def test_non_member_cannot_list_invitations(self):
        outsider = User.objects.create_user(
            email='outsider@example.com',
            username='outsider',
            password='Strong-test-password-123',
            email_verified=True,
        )
        self.client.force_authenticate(user=outsider)

        response = self.client.get(
            f'/api/v1/organizations/{self.organization.id}/'
            'invitations/'
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
