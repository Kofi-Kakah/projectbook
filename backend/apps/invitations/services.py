import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone


def create_invitation_token():
    return secrets.token_urlsafe(32)


def hash_invitation_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def invitation_expiry():
    return timezone.now() + timedelta(
        days=settings.INVITATION_EXPIRES_IN_DAYS
    )


def send_invitation_email(invitation, token):
    action_url = (
        f'{settings.FRONTEND_URL.rstrip("/")}/invitations/'
        f'accept?token={token}'
    )
    send_mail(
        subject=f'Invitation to join {invitation.organization.name}',
        message=(
            f'{invitation.invited_by.email} invited you to join '
            f'{invitation.organization.name} on ProjectFlow.\n\n'
            f'Accept the invitation: {action_url}\n\n'
            'This invitation expires soon. If you did not expect it, '
            'you can ignore this email.'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[invitation.email],
        fail_silently=False,
    )
