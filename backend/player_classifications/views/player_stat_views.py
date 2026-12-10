from rest_framework.generics import ListCreateAPIView

from .. import models, serializers
from ..permissions import IsUser


class PlayerStatList(ListCreateAPIView):
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return serializers.PlayerStatSerializer
        return serializers.PlayerStatCreateSerializer

    def get_queryset(self):
        tournaments = self.request.query_params.getlist('tournament')
        teams = self.request.query_params.getlist('team')
        stats = (
            self.request.query_params.getlist('stats')
            or self.request.query_params.getlist('stat')
        )

        filters = {}
        if tournaments:
            filters['tournament_player__tournament__slug__in'] = tournaments
        if teams:
            filters['tournament_player__player__team__slug__in'] = teams
        if stats:
            filters['stat__slug__in'] = stats

        return models.PlayerStat.objects.filter(**filters)

    def get_permissions(self):
        if self.request.method in ['GET', 'POST', 'HEAD', 'OPTIONS']:
            return []
        return [IsUser()]
