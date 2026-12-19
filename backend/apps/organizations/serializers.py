from django.utils.text import slugify
from rest_framework import serializers

from .models import Organization


class OrganizationSerializer(serializers.ModelSerializer):
    owner = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Organization
        fields = (
            'id',
            'name',
            'slug',
            'description',
            'owner',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'slug',
            'owner',
            'created_at',
            'updated_at',
        )

    def create(self, validated_data):
        base_slug = slugify(validated_data['name'])
        if not base_slug:
            base_slug = 'organization'

        slug = base_slug
        suffix = 2
        while Organization.objects.filter(slug=slug).exists():
            slug = f'{base_slug}-{suffix}'
            suffix += 1

        return Organization.objects.create(
            **validated_data,
            slug=slug,
            owner=self.context['request'].user,
        )
