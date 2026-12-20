from dataclasses import dataclass
from pathlib import PurePosixPath
from uuid import UUID, uuid4

from django.conf import settings
from django.core.files.storage import FileSystemStorage

from .validators import ValidatedUpload, validate_upload


@dataclass(frozen=True)
class StoredUpload:
    storage_key: str
    metadata: ValidatedUpload


class PrivateLocalStorage(FileSystemStorage):
    def url(self, name):
        raise ValueError('Private file storage does not expose public URLs.')


def get_private_storage():
    """Return local storage with no public media URL."""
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
