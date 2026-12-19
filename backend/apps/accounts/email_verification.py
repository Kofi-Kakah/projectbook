from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail

EMAIL_VERIFICATION_SALT = 'accounts.email-verification'


def create_verification_token(user):
    return signing.dumps(
        {
            'user_id': str(user.pk),
            'email': user.email,
        },
        salt=EMAIL_VERIFICATION_SALT,
    )


def load_verification_token(token):
    return signing.loads(
        token,
        salt=EMAIL_VERIFICATION_SALT,
        max_age=timedelta(
            hours=settings.EMAIL_VERIFICATION_EXPIRES_IN_HOURS
        ),
    )


def send_verification_email(user):
    token = create_verification_token(user)
    query = urlencode({'token': token})
    verification_url = (
        f'{settings.FRONTEND_URL.rstrip("/")}/verify-email?{query}'
    )
    send_mail(
        subject='Verify your ProjectFlow email',
        message=(
            'Welcome to ProjectFlow.\n\n'
            'Verify your email address by opening this link:\n'
            f'{verification_url}\n\n'
            'If you did not create this account, you can ignore this email.'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
