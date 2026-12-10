from django.shortcuts import HttpResponseRedirect

from frontend.config import API_BASE_URL, API_TIMEOUT
from utils.helpers import get_user_staff_details, render_async

import httpx


async def stats(request):
    user_staff_details = await get_user_staff_details(request)

    if not user_staff_details['user'] or not user_staff_details['user']['is_staff']:
        return HttpResponseRedirect('/')
    elif user_staff_details['refresh_required']:
        return HttpResponseRedirect('/refresh/')
    else:
        pass

    error_message = None
    try:
        async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
            response = await client.get(f'{API_BASE_URL}/stats/')
            response.raise_for_status()
            stats = response.json()
        if not isinstance(stats, list):
            raise ValueError('The stats endpoint returned an unexpected response.')
    except (httpx.HTTPError, ValueError):
        stats = []
        error_message = 'Could not load stats from the API. Please try again.'

    if request.method == 'POST':
        form = request.POST

        name = (form.get('name') or '').strip()
        slug = (form.get('slug') or '').strip()
        raw_value = form.get('value', '')

        if not name or not slug:
            error_message = 'Name and slug are required.'
        else:
            try:
                value = 1 if raw_value == '' else int(raw_value)
            except (TypeError, ValueError):
                error_message = 'Value must be a whole number.'

        if not error_message:
            data = {
                'name': name,
                'slug': slug,
                'value': value,
            }

            try:
                # Check whether the stat already exists.
                async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
                    existing = await client.get(
                        f'{API_BASE_URL}/stats/{slug}/',
                        headers=user_staff_details['headers'],
                    )

                    if existing.status_code == 200:
                        response = await client.patch(
                            f'{API_BASE_URL}/stats/{slug}/',
                            json=data,
                            headers=user_staff_details['headers'],
                        )
                    elif existing.status_code == 404:
                        response = await client.post(
                            f'{API_BASE_URL}/stats/',
                            json=data,
                            headers=user_staff_details['headers'],
                        )
                    else:
                        existing.raise_for_status()

                    response.raise_for_status()
            except httpx.HTTPError:
                error_message = 'The API could not save this stat. Check the details and try again.'
            else:
                return HttpResponseRedirect('/stats/')

    return await render_async(request, 'stats.html', {
            'user_staff_details': user_staff_details,
            'stats': stats,
            'stat_error_message': error_message,
        }
    )
