import uuid

from django.db import models
from django.test import SimpleTestCase

from apps.core.models import UUIDTimeStampedModel


class UUIDTimeStampedModelTests(SimpleTestCase):
    def test_model_has_uuid_and_timestamp_fields(self):
        id_field = UUIDTimeStampedModel._meta.get_field('id')
        created_at_field = UUIDTimeStampedModel._meta.get_field('created_at')
        updated_at_field = UUIDTimeStampedModel._meta.get_field('updated_at')

        self.assertTrue(UUIDTimeStampedModel._meta.abstract)
        self.assertIsInstance(id_field, models.UUIDField)
        self.assertTrue(id_field.primary_key)
        self.assertIs(id_field.default, uuid.uuid4)
        self.assertTrue(created_at_field.auto_now_add)
        self.assertTrue(updated_at_field.auto_now)
