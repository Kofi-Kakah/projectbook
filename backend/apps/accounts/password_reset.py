from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail

PASSWORD_RESET_SALT = 'accounts.password-reset'


def create_password_reset_token(user):
    return signing.dumps(
        {
            'user_id': str(user.pk),
            'email': user.email,
            'password_hash': user.password,
        },
        salt=PASSWORD_RESET_SALT,
    )


def load_password_reset_token(token):
    return signing.loads(
        token,
        salt=PASSWORD_RESET_SALT,
        max_age=timedelta(
            minutes=settings.PASSWORD_RESET_EXPIRES_IN_MINUTES
        ),
    )


def send_password_reset_email(user):
    token = create_password_reset_token(user)
    query = urlencode({'token': token})
    reset_url = (
        f'{settings.FRONTEND_URL.rstrip("/")}/reset-password?{query}'
    )
    send_mail(
        subject='Reset your ProjectFlow password',
        message=(
            'A password reset was requested for your ProjectFlow account.\n\n'
            'Choose a new password by opening this link:\n'
            f'{reset_url}\n\n'
            'This link expires soon. If you did not request a reset, '
            'you can ignore this email.'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
