"""
Base Django settings for ProjectFlow.
Shared across all environments.
"""

from pathlib import Path

import environ

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Initialize environ
env = environ.Env(
    DEBUG=(bool, False),
    SECRET_KEY=(str, ''),
    DJANGO_SECRET_KEY=(str, ''),
    ALLOWED_HOSTS=(list, []),
    DATABASE_URL=(str, ''),
    REDIS_URL=(str, 'redis://127.0.0.1:6379/0'),
    FRONTEND_URL=(str, 'http://localhost:5173'),
    CORS_ALLOWED_ORIGINS=(list, ['http://localhost:5173']),
    EMAIL_HOST=(str, ''),
    EMAIL_PORT=(int, 587),
    EMAIL_HOST_USER=(str, ''),
    EMAIL_HOST_PASSWORD=(str, ''),
    EMAIL_USE_TLS=(bool, True),
    DEFAULT_FROM_EMAIL=(str, ''),
    AWS_ACCESS_KEY_ID=(str, ''),
    AWS_SECRET_ACCESS_KEY=(str, ''),
    AWS_STORAGE_BUCKET_NAME=(str, ''),
    AWS_S3_ENDPOINT_URL=(str, ''),
    AWS_S3_REGION_NAME=(str, 'auto'),
    FILE_STORAGE_BACKEND=(str, 'local'),
    SENTRY_DSN=(str, ''),
    JWT_ACCESS_LIFETIME_MINUTES=(int, 15),
    JWT_REFRESH_LIFETIME_DAYS=(int, 30),
    REFRESH_COOKIE_NAME=(str, 'refresh_token'),
    COOKIE_SECURE=(bool, False),
    COOKIE_SAMESITE=(str, 'Lax'),
    EMAIL_VERIFICATION_EXPIRES_IN_HOURS=(int, 24),
    PASSWORD_RESET_EXPIRES_IN_MINUTES=(int, 30),
    INVITATION_EXPIRES_IN_DAYS=(int, 7),
    AUTH_THROTTLE_RATE=(str, '10/min'),
    WEBSOCKET_PATH=(str, '/ws/'),
    NOTIFICATION_EMAILS_ENABLED=(bool, True),
)

# Read .env file
environ.Env.read_env(BASE_DIR / '.env')

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env('DJANGO_SECRET_KEY') or env('SECRET_KEY')
FRONTEND_URL = env('FRONTEND_URL')
EMAIL_VERIFICATION_EXPIRES_IN_HOURS = env(
    'EMAIL_VERIFICATION_EXPIRES_IN_HOURS'
)
PASSWORD_RESET_EXPIRES_IN_MINUTES = env(
    'PASSWORD_RESET_EXPIRES_IN_MINUTES'
)
INVITATION_EXPIRES_IN_DAYS = env('INVITATION_EXPIRES_IN_DAYS')

# Application definition
INSTALLED_APPS = [
    # Django core
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_filters',
    'channels',
    'storages',
    'django_celery_beat',

    # Local apps
    'apps.core',
    'apps.accounts',
    'apps.organizations',
    'apps.invitations',
    'apps.projects',
    'apps.tasks',
    'apps.comments',
    'apps.files',
    'apps.notifications',
    'apps.activity',
    'apps.analytics',
    'apps.audit_logs',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

# Custom user model
AUTH_USER_MODEL = 'accounts.User'

# Database
# https://docs.djangoproject.com/en/6.0/ref/settings/#databases
DATABASES = {
    'default': env.db('DATABASE_URL', default='sqlite:///db.sqlite3'),
}
DATABASES['default']['CONN_MAX_AGE'] = env.int('DATABASE_CONN_MAX_AGE', default=60)
DATABASES['default']['CONN_HEALTH_CHECKS'] = True
if 'pooler' in str(DATABASES['default'].get('HOST', '')).lower():
    DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True

# Fast cache backend (Redis when enabled, in-process LocMemCache otherwise)
if env.bool('USE_REDIS_CACHE', default=False):
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': env('REDIS_URL'),
        },
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'projectflow-cache',
            'OPTIONS': {
                'MAX_ENTRIES': 5000,
            },
        },
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
# Media files
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'
PRIVATE_FILE_STORAGE_ROOT = Path(env(
    'PRIVATE_FILE_STORAGE_ROOT',
    default=str(BASE_DIR / 'private_uploads'),
))
FILE_STORAGE_BACKEND = env('FILE_STORAGE_BACKEND').lower()
if not PRIVATE_FILE_STORAGE_ROOT.is_absolute():
    PRIVATE_FILE_STORAGE_ROOT = BASE_DIR / PRIVATE_FILE_STORAGE_ROOT
FILE_MAX_IMAGE_SIZE = env.int('FILE_MAX_IMAGE_SIZE', default=5 * 1024 * 1024)
FILE_MAX_DOCUMENT_SIZE = env.int(
    'FILE_MAX_DOCUMENT_SIZE',
    default=15 * 1024 * 1024,
)
FILE_MAX_ATTACHMENT_SIZE = env.int(
    'FILE_MAX_ATTACHMENT_SIZE',
    default=25 * 1024 * 1024,
)

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Django REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'apps.accounts.authentication.CachedJWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_PAGINATION_CLASS': 'config.pagination.SingleQueryPageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
    ),
    'EXCEPTION_HANDLER': 'config.exceptions.custom_exception_handler',
}

# Simple JWT
from datetime import timedelta

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=env('JWT_ACCESS_LIFETIME_MINUTES')),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=env('JWT_REFRESH_LIFETIME_DAYS')),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'VERIFYING_KEY': None,
    'AUDIENCE': None,
    'ISSUER': None,
    'JWK_URL': None,
    'LEEWAY': 0,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
    'USER_AUTHENTICATION_RULE': 'rest_framework_simplejwt.authentication.default_user_authentication_rule',
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
    'TOKEN_TYPE_CLAIM': 'token_type',
    'TOKEN_USER_CLASS': 'rest_framework_simplejwt.models.TokenUser',
    'JTI_CLAIM': 'jti',
    'SLIDING_TOKEN_REFRESH_EXP_CLAIM': 'refresh_exp',
    'SLIDING_TOKEN_LIFETIME': timedelta(minutes=env('JWT_ACCESS_LIFETIME_MINUTES')),
    'SLIDING_TOKEN_REFRESH_LIFETIME': timedelta(days=env('JWT_REFRESH_LIFETIME_DAYS')),
    'AUTH_COOKIE': env('REFRESH_COOKIE_NAME'),
    'AUTH_COOKIE_DOMAIN': None,
    'AUTH_COOKIE_SECURE': env('COOKIE_SECURE'),
    'AUTH_COOKIE_HTTP_ONLY': True,
    'AUTH_COOKIE_PATH': '/',
    'AUTH_COOKIE_SAMESITE': env('COOKIE_SAMESITE'),
}

# CORS
CORS_ALLOWED_ORIGINS = env('CORS_ALLOWED_ORIGINS')
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]

CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS', default=['http://localhost:5173'])

# Channels (WebSockets)
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [env('REDIS_URL')],
        },
    },
}

# Celery
CELERY_BROKER_URL = env('CELERY_BROKER_URL', default=env('REDIS_URL'))
CELERY_RESULT_BACKEND = env('CELERY_RESULT_BACKEND', default=env('REDIS_URL'))
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'

# Email
EMAIL_BACKEND = env('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = env('EMAIL_HOST')
EMAIL_PORT = env('EMAIL_PORT')
EMAIL_USE_TLS = env('EMAIL_USE_TLS')
EMAIL_HOST_USER = env('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL')

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}

# Security
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# Sentry
SENTRY_DSN = env('SENTRY_DSN', default='')

# ProjectFlow Brand Colors (for reference in templates/API)
PROJECTFLOW_COLORS = {
    'PRIMARY_BLUE': '#1664B0',
    'WARM_BEIGE': '#EFE8DE',
    'CRIMSON_RED': '#D21624',
}

# Rate limiting
REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = [
    'rest_framework.throttling.AnonRateThrottle',
    'rest_framework.throttling.UserRateThrottle',
]
REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {
    'anon': env('AUTH_THROTTLE_RATE'),
    'user': '100/min',
    'auth': env('AUTH_THROTTLE_RATE'),
}

# WebSocket path
WEBSOCKET_PATH = env('WEBSOCKET_PATH')
NOTIFICATION_EMAILS_ENABLED = env('NOTIFICATION_EMAILS_ENABLED')
