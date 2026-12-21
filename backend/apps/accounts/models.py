from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from apps.core.models import UUIDTimeStampedModel


class User(AbstractUser, UUIDTimeStampedModel):
    email = models.EmailField(unique=True)
    email_verified = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(blank=True, null=True)
    profile_picture = models.ImageField(
        upload_to='profile-pictures/%Y/%m/',
        blank=True,
        null=True,
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta(AbstractUser.Meta):
        swappable = 'AUTH_USER_MODEL'


@receiver(post_delete, sender=User)
def delete_profile_picture(sender, instance, **kwargs):
    if instance.profile_picture:
        instance.profile_picture.delete(save=False)


@receiver([post_save, post_delete], sender=User)
def clear_cached_jwt_user(sender, instance, **kwargs):
    from .authentication import invalidate_user_cache

    invalidate_user_cache(instance.pk)
