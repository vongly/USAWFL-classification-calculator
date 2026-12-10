from rest_framework.generics import ListCreateAPIView, RetrieveUpdateAPIView

from .. import models, serializers
from ..permissions import IsStaffUser


class StatList(ListCreateAPIView):
    serializer_class = serializers.StatSerializer

    def get_queryset(self):
        is_active = self.request.query_params.get('is_active')
        stat_slugs = (
            self.request.query_params.getlist('stats')
            or self.request.query_params.getlist('slug')
        )

        filters = {}
        if is_active and is_active.lower() in ['true', 'false']:
            filters['is_active'] = is_active.lower() == 'true'
        if stat_slugs:
            filters['slug__in'] = stat_slugs

        return models.Stat.objects.filter(**filters).order_by('name')

    def get_permissions(self):
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            return []
        return [IsStaffUser()]


class StatDetail(RetrieveUpdateAPIView):
    serializer_class = serializers.StatSerializer
    queryset = models.Stat.objects.all()
    lookup_field = 'slug'

    def get_permissions(self):
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            return []
        return [IsStaffUser()]
