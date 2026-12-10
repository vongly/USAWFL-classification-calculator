import httpx
import jwt
from asgiref.sync import sync_to_async
from django.shortcuts import render

from frontend.config import (
    API_BASE_URL,
    DJANGO_SECRET,
    TOKEN_NAME
)

async def get_user_staff_details(
    request,
    api_base_url: str = API_BASE_URL,
    api_key: str = DJANGO_SECRET,
    token_name: str = TOKEN_NAME,
    fetch_user: bool = True,
    force_user_refresh: bool = False,
):
    cached_details = getattr(request, 'user_staff_details', None)
    if cached_details is not None and (
        not fetch_user or (cached_details.get('user_loaded') and not force_user_refresh)
    ):
        return cached_details

    access_token = request.COOKIES.get(f'{ token_name }_access')

    headers = None
    user = None
    refresh_required = False
    user_id = None

    await set_session_item(request, 'previous_url', request.path)
    
    if access_token:
        headers = {
            'Authorization': f'Bearer { access_token }'
        }

        try:
            payload = jwt.decode(access_token, api_key, algorithms='HS256')
            user_id = payload.get('user_id')            
            if user_id:
                cache_key = f'api_user_{ user_id }'
                if fetch_user:
                    if not force_user_refresh:
                        user = await get_session_item(request, cache_key)

                    if user is None:
                        timeout = httpx.Timeout(5.0, connect=2.0)
                        async with httpx.AsyncClient(timeout=timeout) as client:
                            response = await client.get(
                                f'{ api_base_url }/user/{ user_id }',
                                headers=headers,
                            )
                        response.raise_for_status()
                        user = response.json()
                        await set_session_item(request, cache_key, user)

        except jwt.ExpiredSignatureError:
            refresh_required = True
        except:
            pass

    user_details = {
        'headers': headers,
        'user': user,
        'access_token': access_token,
        'refresh_required': refresh_required,
        'api_base_url': api_base_url,
        'token_name': token_name,
        'authenticated': bool(access_token) and not refresh_required,
        'user_loaded': fetch_user,
        'user_id': user_id,
    }

    request.user_staff_details = user_details
    return user_details

async def delete_session_item(request, item):
    await sync_to_async(request.session.pop, thread_sensitive=True)(item, None)


async def get_session_item(request, item, default=None):
    return await sync_to_async(request.session.get, thread_sensitive=True)(item, default)


async def set_session_item(request, item, value):
    await sync_to_async(request.session.__setitem__, thread_sensitive=True)(item, value)


async def flush_session(request):
    await sync_to_async(request.session.flush, thread_sensitive=True)()


async def render_async(request, template_name, context=None):
    return await sync_to_async(render, thread_sensitive=True)(
        request,
        template_name,
        context=context,
    )

async def cached_api_get(
    client,
    url,
    cache_key,
    params=None,
    timeout=3600,
):
    from django.core.cache import cache

    data = await cache.aget(cache_key)

    if data is not None:
        return data

    response = await client.get(url, params=params)
    response.raise_for_status()

    data = response.json()

    await cache.aset(cache_key, data, timeout=timeout)

    return data