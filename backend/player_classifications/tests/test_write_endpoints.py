from datetime import date

from django.urls import reverse

from .base import APIBaseTestCase
from ..models import Player, Stat, Team, Tournament, TournamentPlayer, Veteran


class ProtectedWriteEndpointTests(APIBaseTestCase):
    def assert_denied(self, response):
        self.assertIn(response.status_code, (401, 403))

    def test_tournament_create_requires_staff_and_persists_for_staff(self):
        payload = {
            'number': 3,
            'year': 2027,
            'city': 'Vancouver',
            'state': 'BC',
            'date': '2027-07-10',
            'slug': 'vancouver-2027',
        }

        self.assert_denied(self.client.post(reverse('tournament-list'), payload))
        self.authenticate_as_regular_user()
        self.assertEqual(
            self.client.post(reverse('tournament-list'), payload).status_code,
            403,
        )

        self.authenticate_as_staff()
        response = self.client.post(reverse('tournament-list'), payload)

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Tournament.objects.filter(slug='vancouver-2027').exists())

    def test_team_create_requires_staff(self):
        payload = {
            'name': 'Sharks',
            'city': 'Vancouver',
            'state': 'BC',
            'slug': 'vancouver-sharks',
        }
        self.assert_denied(self.client.post(reverse('team-list'), payload))

        self.authenticate_as_staff()
        response = self.client.post(reverse('team-list'), payload)

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Team.objects.filter(slug='vancouver-sharks').exists())

    def test_player_bulk_create_and_empty_bulk_request(self):
        self.authenticate_as_staff()
        url = reverse('player-list')
        response = self.client.post(
            url,
            [
                {
                    'first_name': 'Drew',
                    'last_name': 'Davis',
                    'team': self.eagles.pk,
                },
                {
                    'first_name': 'Elliot',
                    'last_name': 'Evans',
                    'team': self.tigers.pk,
                },
            ],
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.data), 2)
        self.assertTrue(Player.objects.filter(first_name='Drew').exists())

        empty_response = self.client.post(url, [], format='json')
        self.assertEqual(empty_response.status_code, 201)
        self.assertEqual(empty_response.data, [])

    def test_player_create_rejects_invalid_team(self):
        self.authenticate_as_staff()
        missing_team_id = Team.objects.order_by('-pk').values_list('pk', flat=True).first() + 1
        response = self.client.post(
            reverse('player-list'),
            {'first_name': 'Drew', 'last_name': 'Davis', 'team': missing_team_id},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Player.objects.filter(first_name='Drew').count(), 0)

    def test_veteran_bulk_create_requires_staff(self):
        payload = [{'player': self.casey.pk}]
        self.assert_denied(
            self.client.post(reverse('veteran-list'), payload, format='json')
        )

        self.authenticate_as_staff()
        response = self.client.post(
            reverse('veteran-list'), payload, format='json'
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Veteran.objects.filter(player=self.casey).exists())

    def test_stat_create_requires_staff(self):
        payload = {'name': 'Safety', 'value': 2, 'slug': 'safety'}
        self.assert_denied(self.client.post(reverse('stat-list'), payload))

        self.authenticate_as_staff()
        response = self.client.post(reverse('stat-list'), payload)

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Stat.objects.filter(slug='safety').exists())

    def test_stat_update_requires_staff(self):
        url = reverse('stat-detail', kwargs={'slug': self.touchdown.slug})
        self.assert_denied(self.client.patch(url, {'value': 5}))

        self.authenticate_as_staff()
        response = self.client.patch(url, {'value': 5})

        self.assertEqual(response.status_code, 200)
        self.touchdown.refresh_from_db()
        self.assertEqual(self.touchdown.value, 5)

    def test_tournament_player_bulk_create_and_update(self):
        self.authenticate_as_staff()
        extra_tournament = Tournament.objects.create(
            number=1,
            year=self.tournament.year + 1,
            city='Vancouver',
            state='BC',
            date=date(self.tournament.year + 1, 7, 10),
            slug='test-vancouver-tournament',
        )
        response = self.client.post(
            reverse('tournament-player-create-update'),
            [
                {
                    'tournament': extra_tournament.pk,
                    'player': self.blair.pk,
                    'player_number': 10,
                    'classification_value': 3,
                },
                {
                    'id': self.alex_tournament_player.pk,
                    'player_number': 12,
                },
            ],
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['created']), 1)
        self.assertEqual(len(response.data['updated']), 1)
        self.assertEqual(response.data['errors'], [])

        self.alex_tournament_player.refresh_from_db()
        self.assertEqual(self.alex_tournament_player.player_number, 12)
        self.assertTrue(
            TournamentPlayer.objects.filter(
                tournament=extra_tournament,
                player=self.blair,
                player_number=10,
            ).exists()
        )

    def test_tournament_player_create_update_reports_invalid_items(self):
        self.authenticate_as_staff()
        response = self.client.post(
            reverse('tournament-player-create-update'),
            [{'player_number': 10}],
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['created'], [])
        self.assertEqual(response.data['updated'], [])
        self.assertEqual(len(response.data['errors']), 1)

    def test_tournament_player_create_update_requires_staff(self):
        response = self.client.post(
            reverse('tournament-player-create-update'), [], format='json'
        )

        self.assert_denied(response)
