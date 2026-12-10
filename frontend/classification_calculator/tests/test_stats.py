import json
from unittest.mock import AsyncMock, patch

from django.test import SimpleTestCase
from django.urls import reverse

from .helpers import ANONYMOUS_USER_DETAILS, FakeAPIResponse, FakeAsyncClient, make_user_details



class FrontendViewTests(SimpleTestCase):
    async def test_player_stat_proxy_requires_authentication(self):
        response = await self.async_client.post(
            reverse('create_player_stat'),
            data=json.dumps({'stat': 1, 'tournament_player': 2, 'opponent': 3}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()['detail'], 'Authentication required.')


    async def test_player_stat_proxy_forwards_payload_and_bearer_token(self):
        from classification_calculator.views import main_views

        payload = {'stat': 1, 'tournament_player': 2, 'opponent': 3}
        user_details = {
            'authenticated': True,
            'refresh_required': False,
            'headers': {'Authorization': 'Bearer test-token'},
        }
        api_client = FakeAsyncClient(
            post_handler=lambda url, kwargs: FakeAPIResponse(
                {'id': 5, **payload}, status_code=201
            )
        )

        with (
            patch(
                'utils.middleware.get_user_staff_details',
                new_callable=AsyncMock,
                return_value=user_details,
            ),
            patch.object(main_views.httpx, 'AsyncClient', return_value=api_client),
        ):
            response = await self.async_client.post(
                reverse('create_player_stat'),
                data=json.dumps(payload),
                content_type='application/json',
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['id'], 5)
        self.assertEqual(api_client.calls[0][2]['json'], payload)
        self.assertEqual(
            api_client.calls[0][2]['headers']['Authorization'],
            'Bearer test-token',
        )


    async def test_stats_form_creates_a_new_stat(self):
        from classification_calculator.views import stats_views

        api_client = FakeAsyncClient(
            get_handler=lambda url, kwargs: (
                FakeAPIResponse([])
                if url.endswith('/stats/')
                else FakeAPIResponse({}, status_code=404)
            ),
            post_handler=lambda url, kwargs: FakeAPIResponse(
                {'name': 'Touchdown', 'slug': 'td', 'value': 1},
                status_code=201,
            ),
        )
        user_details = make_user_details(
            user={'is_staff': True},
            headers={'Authorization': 'Bearer test-token'},
        )

        with (
            patch(
                'utils.middleware.get_user_staff_details',
                new_callable=AsyncMock,
                return_value=ANONYMOUS_USER_DETAILS,
            ),
            patch.object(
                stats_views,
                'get_user_staff_details',
                new_callable=AsyncMock,
                return_value=user_details,
            ),
            patch.object(stats_views.httpx, 'AsyncClient', return_value=api_client),
        ):
            response = await self.async_client.post(
                reverse('stats'),
                {'name': 'Touchdown', 'slug': 'td', 'value': ''},
            )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['Location'], reverse('stats'))
        post_call = next(call for call in api_client.calls if call[0] == 'POST')
        self.assertTrue(post_call[1].endswith('/stats/'))
        self.assertEqual(
            post_call[2]['json'],
            {'name': 'Touchdown', 'slug': 'td', 'value': 1},
        )
        self.assertEqual(
            post_call[2]['headers']['Authorization'], 'Bearer test-token'
        )


    async def test_stats_form_updates_an_existing_stat(self):
        from classification_calculator.views import stats_views

        api_client = FakeAsyncClient(
            get_handler=lambda url, kwargs: (
                FakeAPIResponse([{'name': 'Touchdown', 'slug': 'td', 'value': 1}])
                if url.endswith('/stats/')
                else FakeAPIResponse({'name': 'Touchdown', 'slug': 'td', 'value': 1})
            ),
            patch_handler=lambda url, kwargs: FakeAPIResponse(
                {'name': 'Touchdown', 'slug': 'td', 'value': 4}
            ),
        )
        user_details = make_user_details(
            user={'is_staff': True},
            headers={'Authorization': 'Bearer test-token'},
        )

        with (
            patch(
                'utils.middleware.get_user_staff_details',
                new_callable=AsyncMock,
                return_value=ANONYMOUS_USER_DETAILS,
            ),
            patch.object(
                stats_views,
                'get_user_staff_details',
                new_callable=AsyncMock,
                return_value=user_details,
            ),
            patch.object(stats_views.httpx, 'AsyncClient', return_value=api_client),
        ):
            response = await self.async_client.post(
                reverse('stats'),
                {'name': 'Touchdown', 'slug': 'td', 'value': '4'},
            )

        self.assertEqual(response.status_code, 302)
        patch_call = next(call for call in api_client.calls if call[0] == 'PATCH')
        self.assertTrue(patch_call[1].endswith('/stats/td/'))
        self.assertEqual(
            patch_call[2]['json'],
            {'name': 'Touchdown', 'slug': 'td', 'value': 4},
        )


    async def test_stats_form_rejects_invalid_value_without_writing(self):
        from classification_calculator.views import stats_views

        api_client = FakeAsyncClient(
            get_handler=lambda url, kwargs: FakeAPIResponse([])
        )
        user_details = make_user_details(user={'is_staff': True})

        with (
            patch(
                'utils.middleware.get_user_staff_details',
                new_callable=AsyncMock,
                return_value=ANONYMOUS_USER_DETAILS,
            ),
            patch.object(
                stats_views,
                'get_user_staff_details',
                new_callable=AsyncMock,
                return_value=user_details,
            ),
            patch.object(stats_views.httpx, 'AsyncClient', return_value=api_client),
        ):
            response = await self.async_client.post(
                reverse('stats'),
                {'name': 'Touchdown', 'slug': 'td', 'value': 'not-a-number'},
            )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Value must be a whole number.')
        self.assertFalse(any(call[0] in ('POST', 'PATCH') for call in api_client.calls))


    async def test_stats_form_displays_api_validation_error(self):
        from classification_calculator.views import stats_views

        api_client = FakeAsyncClient(
            get_handler=lambda url, kwargs: (
                FakeAPIResponse([])
                if url.endswith('/stats/')
                else FakeAPIResponse({}, status_code=404)
            ),
            post_handler=lambda url, kwargs: FakeAPIResponse(
                {'slug': ['Already exists']}, status_code=400
            ),
        )
        user_details = make_user_details(user={'is_staff': True})

        with (
            patch(
                'utils.middleware.get_user_staff_details',
                new_callable=AsyncMock,
                return_value=ANONYMOUS_USER_DETAILS,
            ),
            patch.object(
                stats_views,
                'get_user_staff_details',
                new_callable=AsyncMock,
                return_value=user_details,
            ),
            patch.object(stats_views.httpx, 'AsyncClient', return_value=api_client),
        ):
            response = await self.async_client.post(
                reverse('stats'),
                {'name': 'Touchdown', 'slug': 'td', 'value': '1'},
            )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'The API could not save this stat.')

