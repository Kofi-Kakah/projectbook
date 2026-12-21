from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import AccessToken


@database_sync_to_async
def get_user_from_access_token(raw_token):
    try:
        token = AccessToken(raw_token)
        user_id = token['user_id']
    except (InvalidToken, TokenError, KeyError):
        return AnonymousUser()
    user = get_user_model().objects.filter(
        pk=user_id,
        is_active=True,
    ).first()
    return user or AnonymousUser()


class JwtWebSocketMiddleware(BaseMiddleware):
    """Authenticate WebSockets with an access token in a subprotocol."""

    async def __call__(self, scope, receive, send):
        raw_token = None
        for protocol in scope.get('subprotocols', []):
            if protocol.startswith('jwt.'):
                raw_token = protocol[4:]
                break
        scope = dict(scope)
        scope['user'] = (
            await get_user_from_access_token(raw_token)
            if raw_token
            else AnonymousUser()
        )
        return await super().__call__(scope, receive, send)
