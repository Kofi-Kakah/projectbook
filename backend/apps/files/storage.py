from dataclasses import dataclass
from pathlib import PurePosixPath
from uuid import UUID, uuid4

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.http import content_disposition_header
from storages.backends.s3boto3 import S3Boto3Storage

from .validators import ValidatedUpload, validate_upload


@dataclass(frozen=True)
class StoredUpload:
    storage_key: str
    metadata: ValidatedUpload


class PrivateLocalStorage(FileSystemStorage):
    def url(self, name):
        raise ValueError('Private file storage does not expose public URLs.')


class PrivateR2Storage(S3Boto3Storage):
    """Private Cloudflare R2 storage using its S3-compatible API."""

    def __init__(self, **kwargs):
        kwargs.setdefault('access_key', settings.AWS_ACCESS_KEY_ID)
        kwargs.setdefault('secret_key', settings.AWS_SECRET_ACCESS_KEY)
        kwargs.setdefault('bucket_name', settings.AWS_STORAGE_BUCKET_NAME)
        kwargs.setdefault('endpoint_url', settings.AWS_S3_ENDPOINT_URL)
        kwargs.setdefault('region_name', settings.AWS_S3_REGION_NAME)
        kwargs.setdefault('default_acl', None)
        kwargs.setdefault('querystring_auth', True)
        kwargs.setdefault('file_overwrite', False)
        kwargs.setdefault('custom_domain', None)
        kwargs.setdefault('addressing_style', 'path')
        super().__init__(**kwargs)

    def url(self, name, *args, **kwargs):
        raise ValueError('Private file storage does not expose public URLs.')

    def signed_download_url(self, name, filename, content_type, *, expire=300):
        return super().url(
            name,
            parameters={
                'ResponseContentDisposition': content_disposition_header(
                    True,
                    filename,
                ),
                'ResponseContentType': content_type,
            },
            expire=expire,
        )


def get_private_storage():
    """Return the configured private local or R2 file storage."""
    if settings.FILE_STORAGE_BACKEND == 'r2':
        return PrivateR2Storage()
    if settings.FILE_STORAGE_BACKEND != 'local':
        raise ValueError('FILE_STORAGE_BACKEND must be local or r2.')
    return PrivateLocalStorage(
        location=settings.PRIVATE_FILE_STORAGE_ROOT,
    )


def store_uploaded_file(uploaded_file, organization_id) -> StoredUpload:
    """Validate and stream a file to a random tenant-scoped local key."""
    organization_uuid = UUID(str(organization_id))
    metadata = validate_upload(uploaded_file)
    storage_key = str(PurePosixPath(
        str(organization_uuid),
        f'{uuid4().hex}.{metadata.extension}',
    ))
    saved_key = get_private_storage().save(storage_key, uploaded_file)
    return StoredUpload(storage_key=saved_key, metadata=metadata)
