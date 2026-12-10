from rest_framework import status
from rest_framework.generics import ListCreateAPIView
from rest_framework.response import Response

from .. import models, serializers
from ..permissions import IsStaffUser


class PlayerList(ListCreateAPIView):
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return serializers.PlayerSerializer
        return serializers.PlayerCreateSerializer

    def get_queryset(self):
        team_slugs = self.request.query_params.getlist('team')
        player_ids = self.request.query_params.getlist('pid')

        filters = {}
        if team_slugs:
            filters['team__slug__in'] = team_slugs
        if player_ids:
            filters['id__in'] = player_ids

        return models.Player.objects.filter(**filters).order_by(
            'team__name', 
            'last_name', 
            'first_name',
        )

    def create(self, request, *args, **kwargs):
        is_many = isinstance(request.data, list)
        if is_many and not request.data:
            return Response([], status=status.HTTP_201_CREATED)

        serializer = self.get_serializer(data=request.data, many=is_many)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def get_permissions(self):
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            return []
        return [IsStaffUser()]


class VeteranList(ListCreateAPIView):
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return serializers.VeteranSerializer
        return serializers.VeteranCreateSerializer

    def get_queryset(self):
        team_slugs = self.request.query_params.getlist('team')
        player_ids = self.request.query_params.getlist('pid')

        filters = {}
        if team_slugs:
            filters['player__team__slug__in'] = team_slugs
        if player_ids:
            filters['player__id__in'] = player_ids

        return models.Veteran.objects.filter(**filters).order_by(
            'player__team__name',
            'player__last_name',
            'player__first_name',
        )

    def create(self, request, *args, **kwargs):
        is_many = isinstance(request.data, list)
        if is_many and not request.data:
            return Response([], status=status.HTTP_201_CREATED)

        serializer = self.get_serializer(data=request.data, many=is_many)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def get_permissions(self):
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            return []
        return [IsStaffUser()]
