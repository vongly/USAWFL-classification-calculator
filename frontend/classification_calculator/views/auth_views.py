from django.shortcuts import HttpResponseRedirect

import httpx

from utils.helpers import (
    flush_session,
    get_session_item,
    get_user_staff_details,
    render_async,
)
from frontend.config import (
    API_BASE_URL, 
    API_BASE_URL_EXTERNAL,
    API_TIMEOUT,
    TOKEN_NAME,
)


async def refresh_token(request):
    access_token = request.COOKIES.get(f'{ TOKEN_NAME }_access')

    previous_url = await get_session_item(request, 'previous_url', '/login/')

    try:
        url = f'{ API_BASE_URL }/token/refresh/'
        async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
            call = await client.post(
                url,
                data={'refresh': request.COOKIES.get(f'{ TOKEN_NAME }_refresh')},
            )
        call.raise_for_status()
        tokens = call.json()

        response = HttpResponseRedirect(previous_url)

        response.set_cookie(
            f'{ TOKEN_NAME }_access',
            tokens['access'],
            httponly=True,
            secure=False,
            samesite='Lax',
        )
        response.set_cookie(
            f'{ TOKEN_NAME }_refresh',
            tokens['refresh'],
            httponly=True,
            secure=False,
            samesite='Lax',
        )

        return response

    except:
        if access_token:
            response = HttpResponseRedirect('/login/')
            response.delete_cookie(f'{ TOKEN_NAME }_access')
            response.delete_cookie(f'{ TOKEN_NAME }_refresh')
            return response

        return HttpResponseRedirect('/login/')

async def login(request):
    user_staff_details = request.user_staff_details

    if user_staff_details['authenticated']:
        return HttpResponseRedirect('/')
    else:
        pass

    if request.method == 'POST':
        form = request.POST

        data_validate_user = {
            'username': form.get('username'),
            'password': form.get('password'),
        }

        async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
            call_validate_user = await client.post(
                f'{ API_BASE_URL }/token/',
                data=data_validate_user,
            )

        if call_validate_user.status_code == 200:
            tokens = call_validate_user.json()
            response = HttpResponseRedirect('/')
            response.set_cookie(
                key=f'{ TOKEN_NAME }_access',
                value=tokens['access'],
                httponly=True,
                secure=False,
                samesite='Lax',
            )
            response.set_cookie(
                key=f'{ TOKEN_NAME }_refresh',
                value=tokens['refresh'],
                httponly=True,
                secure=False,
                samesite='Lax',
            )

            return response

        elif call_validate_user.status_code == 401:
            response = 'Incorrect username or password'
            return await render_async(request, 'login.html', {
                    'user_staff_details': user_staff_details,
                    'request': request,
                    'response': response,
                }
            )
        else:
            response = call_validate_user.status_code
            return await render_async(request, 'login.html', {
                    'user_staff_details': user_staff_details,
                    'request': request,
                    'response': response,
                }
            )

    return await render_async(request, 'login.html',{
            'user_staff_details': user_staff_details,
        }
    )

async def logout(request):
    user_staff_details = request.user_staff_details

    if user_staff_details['authenticated']:
        response = HttpResponseRedirect('/')
        response.delete_cookie(f'{ TOKEN_NAME }_access')
        response.delete_cookie(f'{ TOKEN_NAME }_refresh')
        await flush_session(request)
        return response
    return HttpResponseRedirect('/')


async def admin_link(request):
    user_staff_details = await get_user_staff_details(
        request,
        force_user_refresh=True,
    )

    if user_staff_details['refresh_required']:
        return HttpResponseRedirect('/refresh/')

    user = user_staff_details['user']
    if not user or not (user.get('is_staff') or user.get('is_superuser')):
        return HttpResponseRedirect('/')

    return HttpResponseRedirect(f'{API_BASE_URL_EXTERNAL.rstrip("/")}/admin/login/')
