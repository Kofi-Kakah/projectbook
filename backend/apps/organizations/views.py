from rest_framework.generics import CreateAPIView
from rest_framework.permissions import IsAuthenticated

from .serializers import OrganizationSerializer


class OrganizationCreateView(CreateAPIView):
    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated]
