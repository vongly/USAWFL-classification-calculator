from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from player_classifications.models import (
    Player,
    PlayerStat,
    Stat,
    Team,
    Tournament,
    TournamentPlayer,
    Veteran,
)


DEMO_TOURNAMENT_SLUG = "demo-tournament-2026"
DEMO_TEAMS = (
    {
        "name": "Eagles",
        "city": "Seattle",
        "state": "WA",
        "slug": "demo-seattle-eagles",
    },
    {
        "name": "Tigers",
        "city": "Portland",
        "state": "OR",
        "slug": "demo-portland-tigers",
    },
)
DEMO_PLAYER_NAMES = (
    ("James", "Smith"),
    ("Michael", "Johnson"),
    ("Robert", "Williams"),
    ("David", "Brown"),
    ("William", "Jones"),
    ("Richard", "Garcia"),
    ("Joseph", "Miller"),
    ("Thomas", "Davis"),
    ("Christopher", "Rodriguez"),
    ("Daniel", "Martinez"),
)
DEMO_STATS = (
    ("Win", 3, "demo-win"),
    ("Draw", 1, "demo-draw"),
    ("Loss", 0, "demo-loss"),
)


def _upsert_by_fields(model, lookup, defaults=None):
    """Update one demo row or create it, even without a DB uniqueness rule."""
    defaults = defaults or {}
    instance = model.objects.filter(**lookup).order_by("pk").first()
    if instance is None:
        return model.objects.create(**lookup, **defaults)

    changed_fields = []
    for field, value in defaults.items():
        if getattr(instance, field) != value:
            setattr(instance, field, value)
            changed_fields.append(field)
    if changed_fields:
        instance.save(update_fields=changed_fields)
    return instance


class Command(BaseCommand):
    help = "Create or update the demo tournament data without duplicating it"

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Creating or updating demo data...")

        tournament, _ = Tournament.objects.update_or_create(
            slug=DEMO_TOURNAMENT_SLUG,
            defaults={
                "number": 1,
                "year": 2026,
                "city": "Seattle",
                "state": "WA",
                "date": date(2026, 12, 8),
            },
        )

        teams = []
        for team_data in DEMO_TEAMS:
            team, _ = Team.objects.update_or_create(
                slug=team_data["slug"],
                defaults={key: value for key, value in team_data.items() if key != "slug"},
            )
            teams.append(team)

        players_by_team = {}
        for team in teams:
            team_players = []
            for first_name, last_name in DEMO_PLAYER_NAMES:
                player = _upsert_by_fields(
                    Player,
                    {"team": team, "first_name": first_name, "last_name": last_name},
                )
                team_players.append(player)
            players_by_team[team.pk] = team_players

        for team in teams:
            for player in players_by_team[team.pk][:3]:
                _upsert_by_fields(Veteran, {"player": player})

        stats = {}
        for name, value, slug in DEMO_STATS:
            stats[slug], _ = Stat.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "value": value, "is_active": True},
            )

        classifications = (1, 2, 3, 4, 5)
        for team_index, team in enumerate(teams):
            opponent = teams[1 - team_index]
            for index, player in enumerate(players_by_team[team.pk]):
                tournament_player = _upsert_by_fields(
                    TournamentPlayer,
                    {"tournament": tournament, "player": player},
                    {
                        "player_number": index + 1,
                        "classification_value": classifications[index % len(classifications)],
                    },
                )
                result_slug = DEMO_STATS[index % len(DEMO_STATS)][2]
                _upsert_by_fields(
                    PlayerStat,
                    {
                        "tournament_player": tournament_player,
                        "stat": stats[result_slug],
                        "opponent": opponent,
                    },
                )

        team_slugs = [team_data["slug"] for team_data in DEMO_TEAMS]
        demo_players = Player.objects.filter(team__slug__in=team_slugs)
        self.stdout.write(self.style.SUCCESS("Demo data created or updated successfully."))
        self.stdout.write(f"Tournament: {tournament}")
        self.stdout.write(f"Teams: {Team.objects.filter(slug__in=team_slugs).count()}")
        self.stdout.write(f"Players: {demo_players.count()}")
        self.stdout.write(f"Veterans: {Veteran.objects.filter(player__in=demo_players).count()}")
        self.stdout.write(
            "Tournament players: "
            f"{TournamentPlayer.objects.filter(tournament=tournament).count()}"
        )
        self.stdout.write(f"Stats: {Stat.objects.filter(slug__in=[s[2] for s in DEMO_STATS]).count()}")
        self.stdout.write(
            "Player stats: "
            f"{PlayerStat.objects.filter(tournament_player__tournament=tournament).count()}"
        )
