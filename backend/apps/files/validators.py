import csv
import io
import warnings
import zipfile
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

IMAGE_TYPES = {
    'png': ('image/png', 'PNG'),
    'jpg': ('image/jpeg', 'JPEG'),
    'jpeg': ('image/jpeg', 'JPEG'),
    'webp': ('image/webp', 'WEBP'),
}
DOCUMENT_TYPES = {
    'pdf': 'application/pdf',
    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'csv': 'text/csv',
    'txt': 'text/plain',
}
GENERAL_TYPES = {'zip': 'application/zip'}
SUPPORTED_EXTENSIONS = set(IMAGE_TYPES) | set(DOCUMENT_TYPES) | set(GENERAL_TYPES)
ZIP_SIGNATURES = (b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08')
MAX_TEXT_CONTROL_CODEPOINT = 31


@dataclass(frozen=True)
class ValidatedUpload:
    original_filename: str
    extension: str
    mime_type: str
    file_size: int


def max_size_for_extension(extension: str) -> int:
    if extension in IMAGE_TYPES:
        return settings.FILE_MAX_IMAGE_SIZE
    if extension in GENERAL_TYPES:
        return settings.FILE_MAX_ATTACHMENT_SIZE
    return settings.FILE_MAX_DOCUMENT_SIZE


def _read_prefix(uploaded_file, length=8192):
    position = uploaded_file.tell()
    uploaded_file.seek(0)
    prefix = uploaded_file.read(length)
    uploaded_file.seek(position)
    return prefix


def _validate_image(uploaded_file, expected_format):
    position = uploaded_file.tell()
    try:
        uploaded_file.seek(0)
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(uploaded_file) as image:
                actual_format = image.format
                image.verify()
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        UnidentifiedImageError,
        OSError,
        ValueError,
    ) as exc:
        raise ValidationError('File content is not a valid image.') from exc
    finally:
        uploaded_file.seek(position)
    if actual_format != expected_format:
        raise ValidationError('Image content does not match its extension.')


def _validate_archive(uploaded_file, extension):
    position = uploaded_file.tell()
    uploaded_file.seek(0)
    try:
        with zipfile.ZipFile(uploaded_file) as archive:
            names = set(archive.namelist())
    except (zipfile.BadZipFile, OSError) as exc:
        raise ValidationError('File content is not a valid ZIP archive.') from exc
    finally:
        uploaded_file.seek(position)

    if extension == 'docx':
        valid_document = (
            '[Content_Types].xml' in names
            and 'word/document.xml' in names
        )
        if not valid_document:
            raise ValidationError('File content is not a valid DOCX document.')
    elif extension == 'xlsx':
        valid_workbook = (
            '[Content_Types].xml' in names
            and 'xl/workbook.xml' in names
        )
        if not valid_workbook:
            raise ValidationError('File content is not a valid XLSX workbook.')


def _validate_text(uploaded_file, extension):
    position = uploaded_file.tell()
    uploaded_file.seek(0)
    try:
        content = uploaded_file.read().decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        raise ValidationError('Text files must use UTF-8 encoding.') from exc
    finally:
        uploaded_file.seek(position)

    for character in content:
        codepoint = ord(character)
        if codepoint < MAX_TEXT_CONTROL_CODEPOINT and character not in '\n\r\t\f':
            raise ValidationError('Text file contains binary control characters.')
    if extension == 'csv':
        try:
            list(csv.reader(io.StringIO(content), strict=True))
        except csv.Error as exc:
            raise ValidationError('CSV content is malformed.') from exc


def validate_upload(uploaded_file, filename=None) -> ValidatedUpload:
    """Validate extension, size, signature and supported document structure.

    The client-provided MIME type is deliberately ignored. CSV and TXT have
    no unique binary signature, so their UTF-8 text content is checked.
    """
    original_filename = filename or getattr(uploaded_file, 'name', '')
    safe_filename = Path(original_filename).name
    if len(safe_filename) > 255 or any(
        ord(character) < 32 for character in safe_filename
    ):
        raise ValidationError('Filename is invalid or too long.')
    extension = Path(original_filename).suffix.lower().lstrip('.')
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValidationError('This file extension is not supported.')

    file_size = getattr(uploaded_file, 'size', None)
    if file_size is None:
        position = uploaded_file.tell()
        uploaded_file.seek(0, 2)
        file_size = uploaded_file.tell()
        uploaded_file.seek(position)
    if file_size <= 0:
        raise ValidationError('Empty files are not supported.')
    if file_size > max_size_for_extension(extension):
        raise ValidationError('File exceeds the configured size limit.')

    prefix = _read_prefix(uploaded_file)
    if extension in IMAGE_TYPES:
        mime_type, expected_format = IMAGE_TYPES[extension]
        if extension == 'png' and not prefix.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValidationError('File content does not match PNG format.')
        if extension in {'jpg', 'jpeg'} and not prefix.startswith(b'\xff\xd8\xff'):
            raise ValidationError('File content does not match JPEG format.')
        if extension == 'webp' and not (
            len(prefix) >= 12
            and prefix.startswith(b'RIFF')
            and prefix[8:12] == b'WEBP'
        ):
            raise ValidationError('File content does not match WEBP format.')
        _validate_image(uploaded_file, expected_format)
    elif extension == 'pdf':
        if not prefix.startswith(b'%PDF-'):
            raise ValidationError('File content does not match PDF format.')
        mime_type = DOCUMENT_TYPES[extension]
    elif extension in {'docx', 'xlsx', 'zip'}:
        if not prefix.startswith(ZIP_SIGNATURES):
            raise ValidationError('File content does not match ZIP format.')
        _validate_archive(uploaded_file, extension)
        mime_type = (
            GENERAL_TYPES[extension]
            if extension == 'zip'
            else DOCUMENT_TYPES[extension]
        )
    else:
        _validate_text(uploaded_file, extension)
        mime_type = DOCUMENT_TYPES[extension]

    uploaded_file.seek(0)
    return ValidatedUpload(
        original_filename=safe_filename,
        extension=extension,
        mime_type=mime_type,
        file_size=file_size,
    )
