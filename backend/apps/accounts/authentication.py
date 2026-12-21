from django.core.cache import cache
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken
from rest_framework_simplejwt.settings import api_settings

USER_CACHE_TTL_SECONDS = 60
_USER_CACHE_PREFIX = 'auth:jwt_user:'
_MISSING = object()


def user_cache_key(user_id):
    return f'{_USER_CACHE_PREFIX}{user_id}'


def invalidate_user_cache(user_id):
    if user_id is not None:
        cache.delete(user_cache_key(user_id))


class CachedJWTAuthentication(JWTAuthentication):
    """JWT authentication that caches active users briefly to cut per-request DB latency."""

    def get_user(self, validated_token):
        try:
            user_id = validated_token[api_settings.USER_ID_CLAIM]
        except KeyError as exc:
            raise InvalidToken(
                'Token contained no recognizable user identification'
            ) from exc

        key = user_cache_key(user_id)
        user = cache.get(key, _MISSING)
        if user is _MISSING:
            try:
                user = self.user_model.objects.get(
                    **{api_settings.USER_ID_FIELD: user_id}
                )
            except self.user_model.DoesNotExist as exc:
                raise AuthenticationFailed(
                    'User not found',
                    code='user_not_found',
                ) from exc
            cache.set(key, user, timeout=USER_CACHE_TTL_SECONDS)

        if not user.is_active:
            invalidate_user_cache(user_id)
            raise AuthenticationFailed(
                'User is inactive',
                code='user_inactive',
            )

        return user
