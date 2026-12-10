from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from .. import models, serializers
from ..permissions import IsStaffUser


class TournamentPlayerList(ListAPIView):
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return serializers.TournamentPlayerSerializer
        return serializers.TournamentPlayerCreateSerializer

    def get_queryset(self):
        tournament_player_ids = self.request.query_params.getlist('tpid')
        player_ids = self.request.query_params.getlist('pid')
        tournament_slugs = self.request.query_params.getlist('tournament')
        team_slugs = self.request.query_params.getlist('team')

        filters = {}
        if tournament_player_ids:
            filters['id__in'] = [int(value) for value in tournament_player_ids]
        elif player_ids:
            filters['player__id__in'] = [int(value) for value in player_ids]
        else:
            if tournament_slugs:
                filters['tournament__slug__in'] = tournament_slugs
            if team_slugs:
                filters['player__team__slug__in'] = team_slugs

        queryset = models.TournamentPlayer.objects.filter(**filters)

        return queryset.select_related(
            'tournament', 'player__team'
        ).order_by(
            '-tournament__year',
            '-tournament__number',
            'player__team__name',
            'player_number',
        )

    def get_permissions(self):
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            return []
        return [IsStaffUser()]


class TournamentPlayerCreateUpdate(APIView):
    permission_classes = [IsStaffUser()]

    def post(self, request, *args, **kwargs):
        created = []
        updated = []
        errors = []

        for item in request.data:
            obj = None
            if 'id' in item:
                try:
                    obj = models.TournamentPlayer.objects.get(id=item['id'])
                except models.TournamentPlayer.DoesNotExist:
                    pass

            if obj:
                serializer = serializers.TournamentPlayerCreateSerializer(
                    obj, data=item, partial=True
                )
            else:
                serializer = serializers.TournamentPlayerCreateSerializer(data=item)

            if serializer.is_valid():
                instance = serializer.save()
                (updated if obj else created).append(instance)
            else:
                errors.append(serializer.errors)

        result = {
            'created': serializers.TournamentPlayerCreateSerializer(
                created, many=True
            ).data,
            'updated': serializers.TournamentPlayerCreateSerializer(
                updated, many=True
            ).data,
            'errors': errors,
        }
        return Response(result, status=status.HTTP_200_OK)

    def get_permissions(self):
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            return []
        return [IsStaffUser()]
