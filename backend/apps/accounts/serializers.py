from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import (
    TokenBlacklistSerializer,
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken

from apps.organizations.models import Organization

from .email_verification import (
    load_verification_token,
    send_verification_email,
)
from .password_reset import (
    load_password_reset_token,
    send_password_reset_email,
)

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    profile_picture_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id',
            'email',
            'username',
            'first_name',
            'last_name',
            'email_verified',
            'profile_picture_url',
        )
        read_only_fields = fields

    def get_profile_picture_url(self, obj):
        if not obj.profile_picture:
            return None
        request = self.context.get('request')
        url = obj.profile_picture.url
        return request.build_absolute_uri(url) if request else url


class ProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        max_length=150,
        validators=[UnicodeUsernameValidator()],
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name')

    def validate_username(self, value):
        if User.objects.filter(
            username__iexact=value,
        ).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError(
                'A user with this username already exists.'
            )
        return value


class ProfilePictureSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('profile_picture',)

    def validate_profile_picture(self, value):
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                'Profile pictures must be 5 MB or smaller.'
            )
        if value.content_type not in {
            'image/jpeg',
            'image/png',
            'image/webp',
        }:
            raise serializers.ValidationError(
                'Use a JPEG, PNG, or WEBP image.'
            )
        return value

    def update(self, instance, validated_data):
        old_picture = instance.profile_picture
        instance = super().update(instance, validated_data)
        if old_picture and old_picture.name != instance.profile_picture.name:
            old_picture.delete(save=False)
        return instance


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        user = self.context['request'].user
        if not user.check_password(attrs['current_password']):
            raise serializers.ValidationError({
                'current_password': 'The current password is incorrect.',
            })
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.',
            })
        try:
            validate_password(attrs['password'], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({
                'password': list(exc.messages),
            }) from exc
        return attrs

    def create(self, validated_data):
        user = self.context['request'].user
        with transaction.atomic():
            user.set_password(validated_data['password'])
            user.save(update_fields=['password', 'updated_at'])
            revoke_refresh_tokens(user)
        return {'message': 'Password changed successfully.'}


class AccountDeletionSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True)

    def validate_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError(
                'The password is incorrect.'
            )
        if Organization.objects.filter(owner=user).exists():
            raise serializers.ValidationError(
                'Delete or transfer owned organizations before '
                'deleting your account.'
            )
        return value

    def create(self, validated_data):
        user = self.context['request'].user
        with transaction.atomic():
            revoke_refresh_tokens(user)
            user.delete()
        return {'message': 'Account deleted successfully.'}


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    username = serializers.CharField(
        max_length=150,
        validators=[UnicodeUsernameValidator()],
    )
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_email(self, value):
        email = User.objects.normalize_email(value)
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return email

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                'A user with this username already exists.'
            )
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.',
            })

        user = User(
            email=attrs['email'],
            username=attrs['username'],
        )
        try:
            validate_password(attrs['password'], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({
                'password': list(exc.messages),
            }) from exc

        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        with transaction.atomic():
            user = User.objects.create_user(**validated_data)
            send_verification_email(user)
            self._refresh = RefreshToken.for_user(user)
        return user

    def to_representation(self, instance):
        return {
            'user': UserSerializer(instance).data,
            'access': str(self._refresh.access_token),
            'refresh': str(self._refresh),
        }


class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        if not self.user.email_verified:
            raise AuthenticationFailed(
                'Email verification is required.',
                'email_not_verified',
            )
        data['user'] = UserSerializer(self.user).data
        return data


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.CharField(write_only=True)

    def validate(self, attrs):
        try:
            payload = load_verification_token(attrs['token'])
        except (signing.BadSignature, signing.SignatureExpired):
            raise serializers.ValidationError({
                'token': 'The verification link is invalid or expired.',
            }) from None

        user_id = payload.get('user_id')
        email = payload.get('email')
        if not user_id or not email:
            raise serializers.ValidationError({
                'token': 'The verification link is invalid.',
            })

        try:
            user = User.objects.get(
                pk=user_id,
                email__iexact=email,
                is_active=True,
            )
        except (User.DoesNotExist, DjangoValidationError):
            raise serializers.ValidationError({
                'token': 'The verification link is invalid.',
            }) from None

        if not user.email_verified:
            user.email_verified = True
            user.email_verified_at = timezone.now()
            user.save(update_fields=[
                'email_verified',
                'email_verified_at',
                'updated_at',
            ])

        attrs['user'] = user
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def create(self, validated_data):
        email = User.objects.normalize_email(validated_data['email'])
        user = User.objects.filter(
            email__iexact=email,
            is_active=True,
        ).first()
        if user:
            send_password_reset_email(user)
        return {'message': (
            'If an account exists for that email, a password reset '
            'link has been sent.'
        )}


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.',
            })

        try:
            payload = load_password_reset_token(attrs['token'])
        except (signing.BadSignature, signing.SignatureExpired):
            raise serializers.ValidationError({
                'token': 'The reset link is invalid or expired.',
            }) from None

        user_id = payload.get('user_id')
        email = payload.get('email')
        password_hash = payload.get('password_hash')
        if not user_id or not email or not password_hash:
            raise serializers.ValidationError({
                'token': 'The reset link is invalid.',
            })

        try:
            user = User.objects.get(
                pk=user_id,
                email__iexact=email,
                is_active=True,
            )
        except (User.DoesNotExist, DjangoValidationError):
            raise serializers.ValidationError({
                'token': 'The reset link is invalid.',
            }) from None

        if not constant_time_compare(user.password, password_hash):
            raise serializers.ValidationError({
                'token': 'The reset link has already been used.',
            })

        try:
            validate_password(attrs['password'], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({
                'password': list(exc.messages),
            }) from exc

        attrs['user'] = user
        return attrs

    def create(self, validated_data):
        user = validated_data['user']
        with transaction.atomic():
            user.set_password(validated_data['password'])
            user.save(update_fields=['password', 'updated_at'])

            revoke_refresh_tokens(user)
        return {'message': 'Password reset successfully.'}


class CookieTokenRefreshSerializer(TokenRefreshSerializer):
    refresh = serializers.CharField(required=False, write_only=True)

    def validate(self, attrs):
        refresh = attrs.get('refresh')
        if not refresh:
            refresh = self.context['request'].COOKIES.get(
                settings.SIMPLE_JWT['AUTH_COOKIE'] or 'refresh_token'
            )
        if not refresh:
            raise serializers.ValidationError({
                'refresh': 'A refresh token is required.',
            })
        return super().validate({'refresh': refresh})


def revoke_refresh_tokens(user):
    outstanding_tokens = OutstandingToken.objects.filter(user=user)
    BlacklistedToken.objects.bulk_create(
        [
            BlacklistedToken(token=token)
            for token in outstanding_tokens
        ],
        ignore_conflicts=True,
    )


class LogoutSerializer(TokenBlacklistSerializer):
    refresh = serializers.CharField(required=False, write_only=True)

    def validate(self, attrs):
        refresh = attrs.get('refresh')
        if not refresh:
            refresh = self.context['request'].COOKIES.get(
                settings.SIMPLE_JWT['AUTH_COOKIE'] or 'refresh_token'
            )
        if not refresh:
            raise serializers.ValidationError({
                'refresh': 'A refresh token is required.',
            })
        return super().validate({'refresh': refresh})
