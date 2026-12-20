from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import enforce_csrf

from .serializers import (
    FileUploadSerializer,
    StoredFileUploadResponseSerializer,
)


class FileUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @enforce_csrf
    def post(self, request):
        serializer = FileUploadSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        stored_file = serializer.save()
        return Response(
            StoredFileUploadResponseSerializer(stored_file).data,
            status=status.HTTP_201_CREATED,
        )
