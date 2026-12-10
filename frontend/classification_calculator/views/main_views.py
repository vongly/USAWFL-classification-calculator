from django.http import HttpResponse, HttpResponseNotAllowed, JsonResponse
from django.shortcuts import render, HttpResponseRedirect
from django.core.cache import cache

from utils.helpers import (
    delete_session_item, 
    get_session_item, 
    render_async, 
    set_session_item, 
    cached_api_get
)

import asyncio
import httpx
import json

from frontend.config import API_BASE_URL, API_TIMEOUT


def home(request):
    user_staff_details = request.user_staff_details
    
    return render(request, 'home.html', {
            'user_staff_details': user_staff_details,
        }
    )

async def tournament_list(request):
    user_staff_details = request.user_staff_details

    async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
        response = await client.get(f'{ API_BASE_URL }/tournaments/')
        response.raise_for_status()

    tournaments = response.json()
    tournaments = sorted(tournaments, key=lambda x: x['number'], reverse=True)

    years = sorted(set(item['year'] for item in tournaments), reverse=True)

    return await render_async(request, 'tournament_list.html', {
            'user_staff_details': user_staff_details,
            'tournaments': tournaments,
            'years': years,
        }
    )

async def tournament_teams(request, tournament_slug):
    user_staff_details = request.user_staff_details

    async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
        tournament_response, teams_response = await asyncio.gather(
            client.get(f'{ API_BASE_URL }/tournaments/{ tournament_slug }/'),
            client.get(
                f'{ API_BASE_URL }/teams/',
                params={'tournament': tournament_slug},
            ),
        )
    tournament_response.raise_for_status()
    teams_response.raise_for_status()
    tournament = tournament_response.json()
    teams_in_tournament = teams_response.json()

    return await render_async(request, 'tournament_teams.html', {
            'user_staff_details': user_staff_details,
            'teams_in_tournament':teams_in_tournament,
            'tournament':tournament,
        }
    )


async def tournament_team_players(request, tournament_slug, team_slug):
    user_staff_details = request.user_staff_details

    submit_details = await get_session_item(request, 'submit_details')
    if submit_details is not None:
        await delete_session_item(request, 'submit_details')
    selected_opponent = submit_details.get('opponent_selected') if submit_details else None

    # Refresh cache when the user clicks the refresh button
    if request.method == 'POST' and 'refresh-cache' in request.POST:
        cache_keys = [
            f'tournament:{tournament_slug}',
            f'team:{team_slug}',
            f'tournament_players:{tournament_slug}:{team_slug}',
            'active_stats',
            f'tournament_teams:{tournament_slug}',
        ]

        await cache.adelete_many(cache_keys)

        return HttpResponseRedirect(
            f'/tournament/{tournament_slug}/{team_slug}/'
        )

    async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
        tournament, team, tournament_players, stats, teams_in_tournament = (
            await asyncio.gather(
                cached_api_get(
                    client=client,
                    url=f'{API_BASE_URL}/tournaments/{tournament_slug}/',
                    cache_key=f'tournament:{tournament_slug}',
                    timeout=3600,
                ),
                cached_api_get(
                    client=client,
                    url=f'{API_BASE_URL}/teams/{team_slug}/',
                    cache_key=f'team:{team_slug}',
                    timeout=3600,
                ),
                cached_api_get(
                    client=client,
                    url=f'{API_BASE_URL}/tournament_players/',
                    cache_key=f'tournament_players:{tournament_slug}:{team_slug}',
                    params={"tournament": tournament_slug, "team": team_slug},
                    timeout=3600,
                ),
                cached_api_get(
                    client=client,
                    url=f'{API_BASE_URL}/stats/',
                    cache_key='active_stats',
                    params={"active": "true/"},
                    timeout=3600,
                ),
                cached_api_get(
                    client=client,
                    url=f'{API_BASE_URL}/teams/',
                    cache_key=f'tournament_teams:{tournament_slug}',
                    params={"tournament": tournament_slug},
                    timeout=3600,
                ),
            )
        )

    possible_opponents = [
        team for team in teams_in_tournament
        if team['slug'] != team_slug
    ]

    if request.method == 'POST':
        if 'opponent-selected' in request.POST:
            opponent_selected = int(request.POST.get('opponent-selected'))

            submit_details = {
                'opponent_selected': opponent_selected
            }
            await set_session_item(request, 'submit_details', submit_details)

        else:
            opponent_selected = None

        if 'clear' in request.POST:
            pass

        elif 'submit' in request.POST:
            submitted_tournament_player_ids_strings = request.POST.getlist('players_checked')
            submitted_tournament_player_ids = [
                int(id) for id in submitted_tournament_player_ids_strings
            ]
            submitted_players = [
                tournament_player
                for tournament_player in tournament_players
                if tournament_player['id'] in submitted_tournament_player_ids
            ]

            classification_values = [
                int(player['classification_value'])
                for player in submitted_players
            ]

            player_count = len(classification_values)
            classification_total = sum(classification_values)

            submit_details = {
                'player_count': player_count,
                'classification_total': classification_total,
                'opponent_selected': opponent_selected,
                'submitted_tournament_player_ids': submitted_tournament_player_ids
            }

            await set_session_item(request, 'submit_details', submit_details)

            return HttpResponseRedirect(
                f'/tournament/{tournament_slug}/{team_slug}/'
            )

        return HttpResponseRedirect(
            f'/tournament/{tournament_slug}/{team_slug}/'
        )

    return await render_async(request, 'tournament_team_players.html', {
        'user_staff_details': user_staff_details,
        'tournament_slug': tournament_slug,
        'team_slug': team_slug,
        'tournament': tournament,
        'team': team,
        'tournament_players': tournament_players,
        'stats': stats,
        'possible_opponents': possible_opponents,
        'submit_details': submit_details,
        'selected_opponent': selected_opponent,
        'has_selected_opponent': selected_opponent is not None,
    })


async def create_player_stat(request):
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])

    user_staff_details = request.user_staff_details
    if not user_staff_details['authenticated']:
        return JsonResponse({'detail': 'Authentication required.'}, status=401)
    if user_staff_details['refresh_required']:
        return JsonResponse({'detail': 'Session expired.'}, status=401)

    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'detail': 'Invalid JSON body.'}, status=400)

    async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
        response = await client.post(
            f'{ API_BASE_URL }/player_stats/',
            json=payload,
            headers=user_staff_details['headers'],
        )

    return HttpResponse(
        response.content,
        status=response.status_code,
        content_type=response.headers.get('content-type', 'application/json'),
    )

