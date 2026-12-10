from io import StringIO

from django.core.management import call_command

from ..management.commands.demo_data import (
    DEMO_STATS,
    DEMO_TEAMS,
    DEMO_TOURNAMENT_SLUG,
)
from ..models import Player, PlayerStat, Stat, Team, Tournament, TournamentPlayer, Veteran
from .base import APIBaseTestCase


class DemoDataCommandTests(APIBaseTestCase):
    def test_running_demo_data_repeatedly_does_not_duplicate_records(self):
        def counts():
            demo_tournament = Tournament.objects.get(slug=DEMO_TOURNAMENT_SLUG)
            demo_players = Player.objects.filter(
                team__slug__in=[team["slug"] for team in DEMO_TEAMS]
            )
            return (
                Tournament.objects.filter(slug=DEMO_TOURNAMENT_SLUG).count(),
                Team.objects.filter(slug__in=[team["slug"] for team in DEMO_TEAMS]).count(),
                demo_players.count(),
                Veteran.objects.filter(player__in=demo_players).count(),
                TournamentPlayer.objects.filter(tournament=demo_tournament).count(),
                Stat.objects.filter(slug__in=[stat[2] for stat in DEMO_STATS]).count(),
                PlayerStat.objects.filter(
                    tournament_player__tournament=demo_tournament
                ).count(),
            )

        before = counts()
        call_command("demo_data", stdout=StringIO())
        call_command("demo_data", stdout=StringIO())

        self.assertEqual(counts(), before)
