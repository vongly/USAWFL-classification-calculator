from unittest.mock import AsyncMock, patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from django.urls import reverse

from utils.upload_helpers import AddUpdateTournamentPlayers

from .helpers import ANONYMOUS_USER_DETAILS, FakeAPIResponse, FakeAsyncClient, make_user_details



class FrontendViewTests(SimpleTestCase):
    async def test_upload_creates_player_and_updates_existing_tournament_player(self):
        from classification_calculator.views import upload_views

        tournaments = [
            {'id': 1, 'city': 'Seattle', 'year': 2025, 'slug': 'seattle-2025'}
        ]
        teams = [
            {'id': 2, 'city': 'Seattle', 'name': 'Eagles', 'slug': 'seattle-eagles'}
        ]
        existing_player = {
            'id': 10,
            'first_name': 'Jane',
            'last_name': 'Doe',
            'team': {'id': 2},
        }
        new_player = {
            'id': 11,
            'first_name': 'Alex',
            'last_name': 'New',
            'team': {'id': 2},
        }
        existing_tournament_player = {
            'id': 90,
            'player': {'id': 10},
            'tournament': {'id': 1, 'city': 'Seattle', 'year': 2025},
        }
        player_list_calls = 0

        def get_response(url, kwargs):
            nonlocal player_list_calls
            if url.endswith('/tournaments/'):
                return FakeAPIResponse(tournaments)
            if url.endswith('/teams/'):
                return FakeAPIResponse(teams)
            if url.endswith('/tournament_players/'):
                return FakeAPIResponse([existing_tournament_player])
            if url.endswith('/players/'):
                player_list_calls += 1
                return FakeAPIResponse(
                    [existing_player] if player_list_calls == 1
                    else [existing_player, new_player]
                )
            raise AssertionError(f'Unexpected GET request: {url}')

        def post_response(url, kwargs):
            if url.endswith('/players/'):
                return FakeAPIResponse([new_player], status_code=201)
            if url.endswith('/create_update/tournament_players/'):
                return FakeAPIResponse({
                    'created': [{'id': 91, 'player': 11, 'tournament': 1}],
                    'updated': [{'id': 90, 'player': 10, 'tournament': 1}],
                    'errors': [],
                })
            raise AssertionError(f'Unexpected POST request: {url}')

        api_client = FakeAsyncClient(
            get_handler=get_response,
            post_handler=post_response,
        )
        user_details = make_user_details(
            user={'is_staff': True},
            headers={'Authorization': 'Bearer test-token'},
        )
        csv_content = (
            ','.join(AddUpdateTournamentPlayers.expected_columns)
            + '\n'
            + 'Seattle,2025,Jane,Doe,Seattle,Eagles,5,2\n'
            + 'Seattle,2025,Alex,New,Seattle,Eagles,8,3\n'
        ).encode()
        upload = SimpleUploadedFile('roster.csv', csv_content, content_type='text/csv')

        with (
            patch(
                'utils.middleware.get_user_staff_details',
                new_callable=AsyncMock,
                return_value=ANONYMOUS_USER_DETAILS,
            ),
            patch.object(
                upload_views,
                'get_user_staff_details',
                new_callable=AsyncMock,
                return_value=user_details,
            ),
            patch.object(upload_views.httpx, 'AsyncClient', return_value=api_client),
        ):
            response = await self.async_client.post(
                reverse('upload'), {'upload_file': upload}
            )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['Location'], '/upload/success/')

        player_create = next(
            call for call in api_client.calls
            if call[0] == 'POST' and call[1].endswith('/players/')
        )
        self.assertEqual(
            player_create[2]['json'],
            [{'first_name': 'Alex', 'last_name': 'New', 'team': 2}],
        )

        tournament_player_upload = next(
            call for call in api_client.calls
            if call[0] == 'POST' and call[1].endswith('/create_update/tournament_players/')
        )
        uploaded_records = tournament_player_upload[2]['json']
        existing_record = next(record for record in uploaded_records if record.get('id') == 90)
        new_record = next(record for record in uploaded_records if record['player'] == 11)
        self.assertEqual(existing_record['player_number'], 5)
        self.assertEqual(existing_record['classification_value'], 2)
        self.assertNotIn('id', new_record)
        self.assertEqual(new_record['player_number'], 8)
        self.assertEqual(new_record['classification_value'], 3)
        self.assertEqual(
            tournament_player_upload[2]['headers']['Authorization'],
            'Bearer test-token',
        )


    async def test_upload_rejects_incorrect_csv_data_without_writing(self):
        from classification_calculator.views import upload_views

        api_client = FakeAsyncClient(
            get_handler=lambda url, kwargs: FakeAPIResponse(
                [{'id': 1, 'city': 'Seattle', 'year': 2025, 'slug': 'seattle-2025'}]
                if url.endswith('/tournaments/')
                else [{'id': 2, 'city': 'Seattle', 'name': 'Eagles', 'slug': 'eagles'}]
            )
        )
        user_details = make_user_details(user={'is_staff': True})
        csv_content = (
            ','.join(AddUpdateTournamentPlayers.expected_columns)
            + '\nSeattle,2025,Jane,Doe,Seattle,Eagles,5,not-a-class\n'
        ).encode()
        upload = SimpleUploadedFile('invalid.csv', csv_content, content_type='text/csv')

        with (
            patch(
                'utils.middleware.get_user_staff_details',
                new_callable=AsyncMock,
                return_value=ANONYMOUS_USER_DETAILS,
            ),
            patch.object(
                upload_views,
                'get_user_staff_details',
                new_callable=AsyncMock,
                return_value=user_details,
            ),
            patch.object(upload_views.httpx, 'AsyncClient', return_value=api_client),
        ):
            response = await self.async_client.post(
                reverse('upload'), {'upload_file': upload}
            )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'not in the correct format')
        self.assertFalse(any(call[0] == 'POST' for call in api_client.calls))
        self.assertFalse(any(call[1].endswith('/players/') for call in api_client.calls))


    async def test_upload_rejects_numeric_values_outside_allowed_ranges(self):
        from classification_calculator.views import upload_views

        cases = (
            ('player_number', '-1'),
            ('player_number', '100'),
            ('player_classification_value', '0'),
            ('player_classification_value', '6'),
        )

        for field, value in cases:
            with self.subTest(field=field, value=value):
                api_client = FakeAsyncClient(
                    get_handler=lambda url, kwargs: FakeAPIResponse(
                        [{'id': 1, 'city': 'Seattle', 'year': 2025, 'slug': 'seattle-2025'}]
                        if url.endswith('/tournaments/')
                        else [{'id': 2, 'city': 'Seattle', 'name': 'Eagles', 'slug': 'eagles'}]
                    )
                )
                user_details = make_user_details(user={'is_staff': True})
                row = ['Seattle', '2025', 'Jane', 'Doe', 'Seattle', 'Eagles', '5', '2']
                row[AddUpdateTournamentPlayers.expected_columns.index(field)] = value
                csv_content = (
                    ','.join(AddUpdateTournamentPlayers.expected_columns)
                    + '\n'
                    + ','.join(row)
                    + '\n'
                ).encode()
                upload = SimpleUploadedFile(
                    'invalid-range.csv', csv_content, content_type='text/csv'
                )

                with (
                    patch(
                        'utils.middleware.get_user_staff_details',
                        new_callable=AsyncMock,
                        return_value=ANONYMOUS_USER_DETAILS,
                    ),
                    patch.object(
                        upload_views,
                        'get_user_staff_details',
                        new_callable=AsyncMock,
                        return_value=user_details,
                    ),
                    patch.object(upload_views.httpx, 'AsyncClient', return_value=api_client),
                ):
                    response = await self.async_client.post(
                        reverse('upload'), {'upload_file': upload}
                    )

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'not in the correct format')
                self.assertFalse(any(call[0] in {'POST', 'PATCH'} for call in api_client.calls))


    async def test_upload_displays_error_when_reference_api_returns_failure(self):
        from classification_calculator.views import upload_views

        api_client = FakeAsyncClient(
            get_handler=lambda url, kwargs: FakeAPIResponse([], status_code=503)
        )
        user_details = make_user_details(user={'is_staff': True})

        with (
            patch(
                'utils.middleware.get_user_staff_details',
                new_callable=AsyncMock,
                return_value=ANONYMOUS_USER_DETAILS,
            ),
            patch.object(
                upload_views,
                'get_user_staff_details',
                new_callable=AsyncMock,
                return_value=user_details,
            ),
            patch.object(upload_views.httpx, 'AsyncClient', return_value=api_client),
        ):
            response = await self.async_client.get(reverse('upload'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Could not load tournaments and teams from the API.')

