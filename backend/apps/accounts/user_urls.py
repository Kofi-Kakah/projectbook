from django.urls import path

from .views import (
    PasswordChangeView,
    ProfilePictureView,
    UserProfileView,
)

urlpatterns = [
    path('me/', UserProfileView.as_view(), name='user-profile'),
    path(
        'me/profile-picture/',
        ProfilePictureView.as_view(),
        name='profile-picture',
    ),
    path(
        'me/password/',
        PasswordChangeView.as_view(),
        name='change-password',
    ),
]
