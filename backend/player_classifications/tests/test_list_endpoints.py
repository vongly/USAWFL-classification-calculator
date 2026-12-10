from django.urls import reverse

from ..management.commands.demo_data import (
    DEMO_STATS,
    DEMO_TEAMS,
    DEMO_TOURNAMENT_SLUG,
)
from ..models import PlayerStat, Stat, TournamentPlayer
from .base import APIBaseTestCase


class PublicListEndpointTests(APIBaseTestCase):
    def test_tournament_list_returns_demo_tournament(self):
        response = self.client.get(reverse("tournament-list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {item["slug"] for item in response.data},
            {DEMO_TOURNAMENT_SLUG},
        )

    def test_tournament_detail_looks_up_by_slug(self):
        response = self.client.get(
            reverse("tournament-detail", kwargs={"slug": DEMO_TOURNAMENT_SLUG})
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["city"], self.tournament.city)
        self.assertEqual(response.data["year"], self.tournament.year)

    def test_tournament_detail_returns_404_for_unknown_slug(self):
        response = self.client.get(
            reverse("tournament-detail", kwargs={"slug": "missing-event"})
        )

        self.assertEqual(response.status_code, 404)

    def test_team_list_filters_by_tournament(self):
        response = self.client.get(
            reverse("team-list"), {"tournament": DEMO_TOURNAMENT_SLUG}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {item["slug"] for item in response.data},
            {team["slug"] for team in DEMO_TEAMS},
        )

    def test_team_list_without_tournament_returns_all_demo_teams(self):
        response = self.client.get(reverse("team-list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {item["slug"] for item in response.data},
            {team["slug"] for team in DEMO_TEAMS},
        )

    def test_team_detail_looks_up_by_slug(self):
        response = self.client.get(
            reverse("team-detail", kwargs={"slug": self.eagles.slug})
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], self.eagles.name)

    def test_player_list_combines_repeated_team_and_player_filters(self):
        url = (
            f"{reverse('player-list')}"
            f"?team={self.eagles.slug}&team={self.tigers.slug}"
            f"&pid={self.alex.pk}&pid={self.blair.pk}"
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {item["id"] for item in response.data},
            {self.alex.pk, self.blair.pk},
        )

    def test_player_list_returns_empty_for_nonmatching_filters(self):
        response = self.client.get(
            reverse("player-list"),
            {"team": self.eagles.slug, "pid": self.blair.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_veteran_list_combines_team_and_player_filters(self):
        url = (
            f"{reverse('veteran-list')}"
            f"?team={self.eagles.slug}&team={self.tigers.slug}"
            f"&pid={self.alex.pk}&pid={self.blair.pk}"
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {item["player"]["id"] for item in response.data},
            {self.alex.pk, self.blair.pk},
        )

    def test_tournament_player_list_combines_tournament_and_team_filters(self):
        response = self.client.get(
            reverse("tournament-player-list"),
            {"tournament": DEMO_TOURNAMENT_SLUG, "team": self.eagles.slug},
        )

        self.assertEqual(response.status_code, 200)
        expected_ids = set(
            TournamentPlayer.objects.filter(
                tournament=self.tournament,
                player__team=self.eagles,
            ).values_list("pk", flat=True)
        )
        self.assertEqual(
            {item["id"] for item in response.data},
            expected_ids,
        )

    def test_tournament_player_id_filter_takes_precedence(self):
        response = self.client.get(
            reverse("tournament-player-list"),
            {
                "tpid": [
                    self.alex_tournament_player.pk,
                    self.blair_tournament_player.pk,
                ],
                "tournament": "does-not-match",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {item["id"] for item in response.data},
            {self.alex_tournament_player.pk, self.blair_tournament_player.pk},
        )

    def test_stat_list_filters_by_multiple_slugs_and_active_state(self):
        active_slugs = [DEMO_STATS[0][2], DEMO_STATS[1][2]]
        response = self.client.get(
            reverse("stat-list"), {"stats": active_slugs, "is_active": "true"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual({item["slug"] for item in response.data}, set(active_slugs))

    def test_stat_list_filters_inactive_records(self):
        inactive_stat = Stat.objects.create(
            name="Inactive test stat", value=0, slug="inactive-test", is_active=False
        )
        response = self.client.get(
            reverse("stat-list"), {"is_active": "false"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {item["slug"] for item in response.data}, {inactive_stat.slug}
        )

    def test_player_stat_list_filters_by_multiple_stats_and_relations(self):
        stat_slugs = [DEMO_STATS[0][2], DEMO_STATS[1][2]]
        url = (
            f"{reverse('player-stat-list')}"
            f"?tournament={DEMO_TOURNAMENT_SLUG}&team={self.eagles.slug}"
            f"&stats={stat_slugs[0]}&stats={stat_slugs[1]}"
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        expected_ids = set(
            PlayerStat.objects.filter(
                tournament_player__tournament=self.tournament,
                tournament_player__player__team=self.eagles,
                stat__slug__in=stat_slugs,
            ).values_list("pk", flat=True)
        )
        self.assertEqual({item["id"] for item in response.data}, expected_ids)

    def test_user_detail_returns_only_serialized_user_fields(self):
        response = self.client.get(
            reverse("user-detail", kwargs={"id": self.staff_user.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], self.staff_user.username)
        self.assertTrue(response.data["is_staff"])
        self.assertNotIn("password", response.data)
