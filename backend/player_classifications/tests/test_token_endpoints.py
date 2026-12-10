from django.urls import reverse

from .base import APIBaseTestCase


class TokenEndpointTests(APIBaseTestCase):
    def test_token_obtain_returns_access_and_refresh_tokens(self):
        response = self.client.post(
            reverse('token_obtain_pair'),
            {'username': 'staff-user', 'password': 'test-password'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['access'])
        self.assertTrue(response.data['refresh'])

    def test_token_obtain_rejects_invalid_password(self):
        response = self.client.post(
            reverse('token_obtain_pair'),
            {'username': 'staff-user', 'password': 'wrong-password'},
        )

        self.assertEqual(response.status_code, 401)

    def test_token_refresh_rejects_malformed_token(self):
        response = self.client.post(
            reverse('token_refresh'),
            {'refresh': 'not-a-refresh-token'},
        )

        self.assertEqual(response.status_code, 401)
