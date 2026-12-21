from datetime import timedelta
from functools import wraps

from django.conf import settings
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenViewBase
from rest_framework_simplejwt.tokens import AccessToken

from apps.activity.services import record_activity
from apps.organizations.models import OrganizationMember

from .serializers import (
    AccountDeletionSerializer,
    CookieTokenRefreshSerializer,
    LoginSerializer,
    LogoutSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfilePictureSerializer,
    ProfileSerializer,
    RegisterSerializer,
    UserSerializer,
    VerifyEmailSerializer,
)


def enforce_csrf(view_method):
    decorated_method = method_decorator(csrf_protect)(view_method)

    @wraps(view_method)
    def wrapper(self, request, *args, **kwargs):
        request._dont_enforce_csrf_checks = False
        return decorated_method(self, request, *args, **kwargs)

    return wrapper


def set_refresh_cookie(response, refresh):
    jwt_settings = settings.SIMPLE_JWT
    cookie_name = jwt_settings['AUTH_COOKIE'] or 'refresh_token'
    lifetime = jwt_settings['REFRESH_TOKEN_LIFETIME']
    max_age = int(lifetime.total_seconds()) if isinstance(
        lifetime,
        timedelta,
    ) else None
    response.set_cookie(
        cookie_name,
        refresh,
        max_age=max_age,
        httponly=jwt_settings['AUTH_COOKIE_HTTP_ONLY'],
        secure=jwt_settings['AUTH_COOKIE_SECURE'],
        samesite=jwt_settings['AUTH_COOKIE_SAMESITE'],
        domain=jwt_settings['AUTH_COOKIE_DOMAIN'],
        path=jwt_settings['AUTH_COOKIE_PATH'],
    )


def clear_refresh_cookie(response):
    jwt_settings = settings.SIMPLE_JWT
    cookie_name = jwt_settings['AUTH_COOKIE'] or 'refresh_token'
    response.delete_cookie(
        cookie_name,
        domain=jwt_settings['AUTH_COOKIE_DOMAIN'],
        path=jwt_settings['AUTH_COOKIE_PATH'],
    )


class RegisterView(CreateAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        set_refresh_cookie(response, response.data['refresh'])
        return response


class LoginView(TokenViewBase):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        set_refresh_cookie(response, response.data['refresh'])
        user_id = AccessToken(response.data['access'])['user_id']
        memberships = OrganizationMember.objects.filter(
            user_id=user_id,
        ).select_related('organization', 'user')
        for membership in memberships:
            record_activity(
                organization=membership.organization,
                actor=membership.user,
                action='user_login',
                target_type='user',
                target_id=user_id,
            )
        return response


class RefreshView(TokenViewBase):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = CookieTokenRefreshSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    @enforce_csrf
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        set_refresh_cookie(response, response.data['refresh'])
        return response


class LogoutView(TokenViewBase):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = LogoutSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    @enforce_csrf
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        clear_refresh_cookie(response)
        return response


class VerifyEmailView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = VerifyEmailSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    def post(self, request):
        serializer = self.serializer_class(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        return Response({
            'message': 'Email verified successfully.',
            'user': UserSerializer(user).data,
        })


class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @enforce_csrf
    def patch(self, request):
        serializer = ProfileSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(
            request.user,
            context={'request': request},
        ).data)

    def get(self, request):
        return Response(UserSerializer(
            request.user,
            context={'request': request},
        ).data)

    @enforce_csrf
    def delete(self, request):
        serializer = AccountDeletionSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        return Response(result, status=204)


class ProfilePictureView(APIView):
    permission_classes = [IsAuthenticated]

    @enforce_csrf
    def patch(self, request):
        serializer = ProfilePictureSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(
            request.user,
            context={'request': request},
        ).data)


class PasswordChangeView(APIView):
    permission_classes = [IsAuthenticated]

    @enforce_csrf
    def post(self, request):
        serializer = PasswordChangeSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        return Response(result)


class PasswordResetRequestView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = PasswordResetRequestSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    @enforce_csrf
    def post(self, request):
        serializer = self.serializer_class(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        return Response(result)


class PasswordResetConfirmView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = PasswordResetConfirmSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    @enforce_csrf
    def post(self, request):
        serializer = self.serializer_class(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        return Response(result)
