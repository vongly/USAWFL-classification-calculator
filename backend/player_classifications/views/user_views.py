from django.contrib.auth import get_user_model
from rest_framework.generics import RetrieveAPIView

from ..serializers import UserSerializer


User = get_user_model()


class UserViewSet(RetrieveAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    lookup_field = 'id'
