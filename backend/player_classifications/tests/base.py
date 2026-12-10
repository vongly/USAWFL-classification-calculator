from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APITestCase

from ..management.commands.demo_data import (
    DEMO_PLAYER_NAMES,
    DEMO_STATS,
    DEMO_TOURNAMENT_SLUG,
    DEMO_TEAMS,
)
from ..models import Player, PlayerStat, Stat, Team, Tournament, TournamentPlayer, Veteran


User = get_user_model()


class APIBaseTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        # Keep endpoint fixtures aligned with the app's maintained demo dataset.
        call_command("demo_data", stdout=StringIO())

        cls.staff_user = User.objects.create_user(
            username="staff-user",
            password="test-password",
            is_staff=True,
        )
        cls.regular_user = User.objects.create_user(
            username="regular-user",
            password="test-password",
        )

        cls.tournament = Tournament.objects.get(slug=DEMO_TOURNAMENT_SLUG)
        cls.eagles = Team.objects.get(slug=DEMO_TEAMS[0]["slug"])
        cls.tigers = Team.objects.get(slug=DEMO_TEAMS[1]["slug"])
        cls.alex = Player.objects.get(
            first_name=DEMO_PLAYER_NAMES[0][0],
            last_name=DEMO_PLAYER_NAMES[0][1],
            team=cls.eagles,
        )
        cls.blair = Player.objects.get(
            first_name=DEMO_PLAYER_NAMES[1][0],
            last_name=DEMO_PLAYER_NAMES[1][1],
            team=cls.tigers,
        )
        cls.casey = Player.objects.get(
            first_name=DEMO_PLAYER_NAMES[3][0],
            last_name=DEMO_PLAYER_NAMES[3][1],
            team=cls.eagles,
        )

        cls.alex_tournament_player = TournamentPlayer.objects.get(
            tournament=cls.tournament, player=cls.alex
        )
        cls.blair_tournament_player = TournamentPlayer.objects.get(
            tournament=cls.tournament, player=cls.blair
        )
        cls.alex_veteran = Veteran.objects.get(player=cls.alex)
        cls.blair_veteran = Veteran.objects.get(player=cls.blair)

        cls.touchdown = Stat.objects.get(slug=DEMO_STATS[0][2])
        cls.field_goal = Stat.objects.get(slug=DEMO_STATS[1][2])
        cls.alex_touchdown = PlayerStat.objects.get(
            tournament_player=cls.alex_tournament_player,
            stat=cls.touchdown,
        )

    def authenticate_as_staff(self):
        self.client.force_authenticate(user=self.staff_user)

    def authenticate_as_regular_user(self):
        self.client.force_authenticate(user=self.regular_user)
