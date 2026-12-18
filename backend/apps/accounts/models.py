from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.core.models import UUIDTimeStampedModel


class User(AbstractUser, UUIDTimeStampedModel):
    email = models.EmailField(unique=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta(AbstractUser.Meta):
        swappable = 'AUTH_USER_MODEL'
