from rest_framework.generics import ListCreateAPIView, RetrieveAPIView

from .. import models, serializers
from ..permissions import IsStaffUser


class TournamentList(ListCreateAPIView):
    serializer_class = serializers.TournamentSerializer
    queryset = models.Tournament.objects.all()

    def get_permissions(self):
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            return []
        return [IsStaffUser()]


class TournamentRecord(RetrieveAPIView):
    serializer_class = serializers.TournamentSerializer
    queryset = models.Tournament.objects.all()
    lookup_field = 'slug'

    def get_permissions(self):
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            return []
        return [IsStaffUser()]
