from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import (
    TokenBlacklistSerializer,
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'first_name', 'last_name')
        read_only_fields = fields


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
        user = User.objects.create_user(**validated_data)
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
        data['user'] = UserSerializer(self.user).data
        return data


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
