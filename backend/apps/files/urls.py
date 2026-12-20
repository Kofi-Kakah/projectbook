from django.urls import path

from .views import (
    FileDetailView,
    FileDownloadView,
    FileListView,
    FilePreviewView,
    FileUploadView,
)

urlpatterns = [
    path('', FileListView.as_view(), name='file-list'),
    path('upload/', FileUploadView.as_view(), name='file-upload'),
    path(
        '<uuid:file_id>/download/',
        FileDownloadView.as_view(),
        name='file-download',
    ),
    path(
        '<uuid:file_id>/preview/',
        FilePreviewView.as_view(),
        name='file-preview',
    ),
    path('<uuid:file_id>/', FileDetailView.as_view(), name='file-detail'),
]
