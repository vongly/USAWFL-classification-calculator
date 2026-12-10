from urllib.parse import urlsplit
from unittest.mock import AsyncMock, patch

from django.test import SimpleTestCase
from django.urls import reverse

from .helpers import ANONYMOUS_USER_DETAILS, FakeAPIResponse, FakeAsyncClient, make_user_details



class FrontendViewTests(SimpleTestCase):
    async def test_home_page_renders_without_backend_request(self):
        response = await self.async_client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')


    async def test_tournament_list_renders_api_data(self):
        from classification_calculator.views import main_views

        api_client = FakeAsyncClient(
            get_handler=lambda url, kwargs: FakeAPIResponse([
                {'number': 1, 'year': 2024, 'city': 'Alpha', 'slug': 'alpha'},
                {'number': 2, 'year': 2025, 'city': 'Beta', 'slug': 'beta'},
            ])
        )

        with (
            patch(
                'utils.middleware.get_user_staff_details',
                new_callable=AsyncMock,
                return_value=ANONYMOUS_USER_DETAILS,
            ),
            patch.object(main_views.httpx, 'AsyncClient', return_value=api_client),
        ):
            response = await self.async_client.get(reverse('tournament_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Alpha 2024')
        self.assertContains(response, 'Beta 2025')
        self.assertEqual(len(api_client.calls), 1)


    async def test_tournament_teams_passes_tournament_as_query_param(self):
        from classification_calculator.views import main_views

        def get_response(url, kwargs):
            if '/tournaments/' in url:
                return FakeAPIResponse({
                    'year': 2025,
                    'city': 'Seattle',
                    'slug': 'seattle-2025',
                })
            return FakeAPIResponse([
                {'city': 'Seattle', 'name': 'Eagles', 'slug': 'eagles'}
            ])

        api_client = FakeAsyncClient(get_handler=get_response)
        with (
            patch(
                'utils.middleware.get_user_staff_details',
                new_callable=AsyncMock,
                return_value=ANONYMOUS_USER_DETAILS,
            ),
            patch.object(main_views.httpx, 'AsyncClient', return_value=api_client),
        ):
            response = await self.async_client.get(
                reverse('tournament_teams', kwargs={'tournament_slug': 'seattle-2025'})
            )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Seattle Eagles')
        teams_request = next(call for call in api_client.calls if call[1].endswith('/teams/'))
        self.assertEqual(teams_request[2]['params'], {'tournament': 'seattle-2025'})


    async def test_login_page_renders(self):
        response = await self.async_client.get(reverse('login'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')


    async def test_login_success_sets_token_cookies(self):
        from classification_calculator.views import auth_views

        api_client = FakeAsyncClient(
            post_handler=lambda url, kwargs: FakeAPIResponse({
                'access': 'access-token',
                'refresh': 'refresh-token',
            })
        )
        token_name = 'test_auth'

        with (
            patch(
                'utils.middleware.get_user_staff_details',
                new_callable=AsyncMock,
                return_value=ANONYMOUS_USER_DETAILS,
            ),
            patch.object(auth_views, 'TOKEN_NAME', token_name),
            patch.object(auth_views.httpx, 'AsyncClient', return_value=api_client),
        ):
            response = await self.async_client.post(
                reverse('login'),
                {'username': 'staff', 'password': 'password'},
            )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['Location'], reverse('home'))
        self.assertEqual(
            response.cookies[f'{token_name}_access'].value,
            'access-token',
        )
        self.assertEqual(
            response.cookies[f'{token_name}_refresh'].value,
            'refresh-token',
        )
        self.assertTrue(urlsplit(api_client.calls[0][1]).path.endswith('/token/'))


    async def test_stats_page_redirects_non_staff(self):
        from classification_calculator.views import stats_views

        user_details = make_user_details(user={'is_staff': False})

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
        ):
            response = await self.async_client.get(reverse('stats'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['Location'], reverse('home'))


    async def test_stats_page_loads_for_staff(self):
        from classification_calculator.views import stats_views

        user_details = make_user_details(
            user={'is_staff': True},
            headers={'Authorization': 'Bearer test-token'},
        )
        api_client = FakeAsyncClient(
            get_handler=lambda url, kwargs: FakeAPIResponse([
                {'name': 'Touchdown', 'slug': 'td', 'value': 1}
            ])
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
            response = await self.async_client.get(reverse('stats'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Touchdown')
        self.assertTemplateUsed(response, 'stats.html')


    async def test_upload_page_redirects_non_staff(self):
        from classification_calculator.views import upload_views

        user_details = make_user_details(user={'is_staff': False})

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
        ):
            response = await self.async_client.get(reverse('upload'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['Location'], reverse('home'))


    async def test_upload_page_loads_for_staff(self):
        from classification_calculator.views import upload_views

        user_details = make_user_details(
            user={'is_staff': True},
            headers={'Authorization': 'Bearer test-token'},
        )
        api_client = FakeAsyncClient(
            get_handler=lambda url, kwargs: FakeAPIResponse([])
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
            response = await self.async_client.get(reverse('upload'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'upload_update.html')
        self.assertEqual(len(api_client.calls), 2)

