import json

import httpx


def make_user_details(*, user=None, authenticated=False, refresh_required=False, headers=None):
    return {
        'headers': headers,
        'user': user,
        'admin_url': None,
        'access_token': None,
        'refresh_required': refresh_required,
        'api_base_url': '',
        'token_name': 'auth',
        'authenticated': authenticated,
        'user_loaded': user is not None,
        'user_id': None,
    }


ANONYMOUS_USER_DETAILS = make_user_details()


class FakeAPIResponse:
    def __init__(self, data=None, status_code=200):
        self._data = data
        self.status_code = status_code
        self.headers = {'content-type': 'application/json'}
        self.content = json.dumps(data).encode() if data is not None else b''

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            request = httpx.Request('GET', 'http://api.test/')
            response = httpx.Response(self.status_code, request=request)
            raise httpx.HTTPStatusError(
                f'API returned {self.status_code}',
                request=request,
                response=response,
            )


class FakeAsyncClient:
    def __init__(self, *, get_handler=None, post_handler=None, patch_handler=None):
        self.get_handler = get_handler or (lambda url, kwargs: FakeAPIResponse([]))
        self.post_handler = post_handler or (
            lambda url, kwargs: FakeAPIResponse({}, status_code=201)
        )
        self.patch_handler = patch_handler or (
            lambda url, kwargs: FakeAPIResponse({}, status_code=200)
        )
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def get(self, url, **kwargs):
        self.calls.append(('GET', url, kwargs))
        return self.get_handler(url, kwargs)

    async def post(self, url, **kwargs):
        self.calls.append(('POST', url, kwargs))
        return self.post_handler(url, kwargs)

    async def patch(self, url, **kwargs):
        self.calls.append(('PATCH', url, kwargs))
        return self.patch_handler(url, kwargs)
