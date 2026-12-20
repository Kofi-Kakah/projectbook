from django.http import JsonResponse
from django.urls import include, path
from django.views.decorators.csrf import ensure_csrf_cookie

from .views import health_check


@ensure_csrf_cookie
def csrf_cookie(request):
    return JsonResponse({'detail': 'CSRF cookie set'})


urlpatterns = [
    path('health/', health_check, name='health-check'),
    path('auth/', include('apps.accounts.urls')),
    path('users/', include('apps.accounts.user_urls')),
    path('organizations/', include('apps.organizations.urls')),
    path('auth/csrf/', csrf_cookie, name='csrf-cookie'),
    path('invitations/', include('apps.invitations.urls')),
    path('projects/', include('apps.projects.urls')),
    path('tasks/', include('apps.tasks.urls')),
    path('comments/', include('apps.comments.urls')),
    path('files/', include('apps.files.urls')),
]
