from rest_framework.generics import ListCreateAPIView, RetrieveAPIView

from .. import models, serializers
from ..permissions import IsStaffUser


class TeamList(ListCreateAPIView):
    serializer_class = serializers.TeamSerializer

    def get_queryset(self):
        tournament_slug = self.request.query_params.get('tournament')

        queryset = models.Team.objects.all()
        if tournament_slug:
            team_ids = models.TournamentPlayer.objects.filter(
                tournament__slug=tournament_slug
            ).values_list('player__team', flat=True)
            queryset = queryset.filter(id__in=team_ids).order_by('name')

        return queryset

    def get_permissions(self):
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            return []
        return [IsStaffUser()]


class TeamRecord(RetrieveAPIView):
    serializer_class = serializers.TeamSerializer
    queryset = models.Team.objects.all()
    lookup_field = 'slug'

    def get_permissions(self):
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            return []
        return [IsStaffUser()]
