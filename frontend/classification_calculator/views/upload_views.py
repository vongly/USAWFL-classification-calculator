from django.shortcuts import HttpResponseRedirect
from django.http import HttpResponse

from utils.helpers import (
    delete_session_item,
    get_session_item,
    get_user_staff_details,
    render_async,
    set_session_item,
)
from utils.upload_helpers import AddUpdateTournamentPlayers

import asyncio
import httpx
import pandas as pd
import csv

from frontend.config import API_BASE_URL, API_TIMEOUT


async def _render_upload_error(request, user_staff_details, tournaments, teams, message):
    return await render_async(request, 'upload_update.html', {
        'user_staff_details': user_staff_details,
        'tournaments': tournaments,
        'teams': teams,
        'upload_error_message': message,
    })


async def upload_update(request):
    user_staff_details = await get_user_staff_details(request)

    if not user_staff_details['user'] or not user_staff_details['user']['is_staff']:
        return HttpResponseRedirect('/')
    elif user_staff_details['refresh_required']:
        return HttpResponseRedirect('/refresh/')
    else:
        pass

    await delete_session_item(request, 'template_headers')
    await delete_session_item(request, 'results_created_players')
    await delete_session_item(request, 'results_created_update_tournament_players')

    headers = user_staff_details['headers']

    # For template, allows user to download w/o static file
    expected_columns = AddUpdateTournamentPlayers.expected_columns
    await set_session_item(request, 'template_headers', expected_columns)

    try:
        async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
            tournaments_response, teams_response = await asyncio.gather(
                client.get(f'{ API_BASE_URL }/tournaments/'),
                client.get(f'{ API_BASE_URL }/teams/'),
            )
        tournaments_response.raise_for_status()
        teams_response.raise_for_status()
        tournaments = tournaments_response.json()
        teams = teams_response.json()
        if not isinstance(tournaments, list) or not isinstance(teams, list):
            raise ValueError('The API returned unexpected reference data.')
    except (httpx.HTTPError, ValueError):
        return await _render_upload_error(
            request,
            user_staff_details,
            [],
            [],
            'Could not load tournaments and teams from the API. Please try again.',
        )

    if request.method == 'POST':
        upload_file = request.FILES.get('upload_file')

        if not upload_file:
            return await render_async(request, 'upload_update.html', {
                    'user_staff_details': user_staff_details,
                    'tournaments': tournaments,
                    'teams': teams,
                    'upload_error_message' : 'No File Uploaded',
                }
            )

        # Dataframe
        try:
            df = pd.read_csv(upload_file)
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError):
            return await _render_upload_error(
                request,
                user_staff_details,
                tournaments,
                teams,
                'The uploaded file is not a readable CSV.',
            )
        # Clean Dataframe
        df = df.dropna(how='all')
        if df.empty:
            return await _render_upload_error(
                request,
                user_staff_details,
                tournaments,
                teams,
                'The CSV must contain at least one data row.',
            )
        for column in df.columns:
            df[column.strip().lower()] = df[column].map(lambda x: x.strip() if isinstance(x, str) else x)

        ### Data Validation Checks ###
        upload_file_check = AddUpdateTournamentPlayers(df, tournaments, teams)

        file_checks = (
            upload_file_check.check_expected_columns,
            upload_file_check.check_all_fields_correct_dtype,
            upload_file_check.check_for_blank_cells,
            upload_file_check.check_if_tournaments_exists,
            upload_file_check.check_if_teams_exists,
            upload_file_check.check_class_values_between_1_to_5,
            upload_file_check.check_player_num_between_0_99,
        )
        for check in file_checks:
            upload_error_message = check()
            if upload_error_message:
                return await _render_upload_error(
                    request,
                    user_staff_details,
                    tournaments,
                    teams,
                    upload_error_message,
                )

        upload_file_check.add_tournament_id_to_df()
        upload_file_check.add_team_id_to_df()
        upload_file_check.convert_dtype()
        df = upload_file_check.df

        tournament_slugs = list(set(upload_file_check.create_tournament_slugs_list()))
        team_slugs = list(set(upload_file_check.create_team_slugs_list()))

        try:
            async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
                tournament_players_response, players_response = await asyncio.gather(
                    client.get(
                        f'{ API_BASE_URL }/tournament_players/',
                        params={
                            'tournament': tournament_slugs,
                            'team': team_slugs,
                        },
                    ),
                    client.get(f'{ API_BASE_URL }/players/'),
                )
            tournament_players_response.raise_for_status()
            players_response.raise_for_status()
            tournament_players = tournament_players_response.json()
            players = players_response.json()
            if not isinstance(tournament_players, list) or not isinstance(players, list):
                raise ValueError('The API returned unexpected roster data.')
        except (httpx.HTTPError, ValueError):
            return await _render_upload_error(
                request,
                user_staff_details,
                tournaments,
                teams,
                'Could not load the existing roster from the API. No changes were submitted.',
            )

        ### Upload New Players ###

        # Check which players don't exist
        df['player_first_last_name_team_id_combo'] = ( df['player_first_name'].apply(lambda x: x.lower()) + ' ' + df['player_last_name'].apply(lambda x: x.lower()) + ' ' + df['team_id'].apply(lambda x: str(int(x))) )
        player_last_name_team_id_uploaded = df['player_first_last_name_team_id_combo'].tolist()
        player_last_name_team_id_existing = [ f'{ player["first_name"].lower() } { player["last_name"].lower() } { player["team"]["id"] }' for player in players ]
        players_that_dont_exist = [ t for t in player_last_name_team_id_uploaded if t not in player_last_name_team_id_existing ]

        df_players_to_upload = df[df['player_first_last_name_team_id_combo'].isin(players_that_dont_exist)][[
            'player_first_name',
            'player_last_name',
            'team_id',
        ]].rename(columns={
            'player_first_name': 'first_name',
            'player_last_name': 'last_name',
            'team_id': 'team',
        })

        data_create_players = df_players_to_upload.to_dict(orient='Records')

        # Upload df_players_to_upload into Players model
        try:
            async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
                call_create_players = await client.post(
                    f'{ API_BASE_URL }/players/',
                    json=data_create_players,
                    headers=headers,
                )
            call_create_players.raise_for_status()
            create_players = call_create_players.json()
            if not isinstance(create_players, list):
                raise ValueError('The API returned an unexpected player response.')
        except (httpx.HTTPError, ValueError):
            return await _render_upload_error(
                request,
                user_staff_details,
                tournaments,
                teams,
                'The API could not add the uploaded players. No roster changes were submitted.',
            )

        # Refreshes players variable to include newly upload player_ids
        try:
            async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
                players_response = await client.get(f'{ API_BASE_URL }/players/')
            players_response.raise_for_status()
            players = players_response.json()
            if not isinstance(players, list):
                raise ValueError('The API returned unexpected player data.')
        except (httpx.HTTPError, ValueError):
            return await _render_upload_error(
                request,
                user_staff_details,
                tournaments,
                teams,
                'Could not confirm uploaded players with the API. Please review the roster before retrying.',
            )

        # Adds player_ids to upload records
        player_id_lookup = { f'{ player["first_name"].lower() } { player["last_name"].lower() } { player["team"]["id"] }': player['id'] for player in players }
        df['player_id'] = df['player_first_last_name_team_id_combo'].map(player_id_lookup).fillna(0).astype('int32')

        ### Upload New Players ###

        df_tournament_player = df[[
            'tournament_id',
            'player_id',
            'player_number',
            'player_classification_value',
        ]].rename(columns={
            'tournament_id': 'tournament',
            'player_id': 'player',
            'player_number': 'player_number',
            'player_classification_value': 'classification_value',
        })

        # Needs to determine if current player is already in tournament -> adds tournament_player_id if so
        tournament_city_year_existing = upload_file_check.tournament_city_year_existing
        lookup_existing_tournament_player_id = { (t_p['player']['id'], t_p['tournament']['id']): t_p['id'] for t_p in tournament_players if f'{ t_p["tournament"]["city"].lower() } { t_p["tournament"]["year"] }' in tournament_city_year_existing}

        df_tournament_player['id'] = df_tournament_player.apply(
            lambda row: lookup_existing_tournament_player_id.get((row['player'], row['tournament'])),
            axis=1
        ).fillna(0).astype('int32')

        data_create_update_tournament_players = df_tournament_player.to_dict(orient='Records')

        for record in data_create_update_tournament_players:
            keys_to_remove = [key for key, value in record.items() if key == 'id' and value == 0]

            for key in keys_to_remove:
                del record[key]

        # Uploads new players in tournament, updates existing players in tournament
        try:
            async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
                call_create_update_tournament_players = await client.post(
                    f'{ API_BASE_URL }/create_update/tournament_players/',
                    json=data_create_update_tournament_players,
                    headers=headers,
                )
            call_create_update_tournament_players.raise_for_status()
            create_update_tournament_players = call_create_update_tournament_players.json()
            if not isinstance(create_update_tournament_players, dict) or not all(
                isinstance(create_update_tournament_players.get(key), list)
                for key in ('created', 'updated', 'errors')
            ):
                raise ValueError('The API returned an unexpected roster update response.')
        except (httpx.HTTPError, ValueError):
            return await _render_upload_error(
                request,
                user_staff_details,
                tournaments,
                teams,
                'The API could not add or update tournament players. Please review the roster before retrying.',
            )

        # Adds session variables to show results
        await set_session_item(request, 'results_created_players', create_players)
        await set_session_item(request, 'results_created_update_tournament_players', create_update_tournament_players)

        return HttpResponseRedirect('/upload/success/')

    return await render_async(request, 'upload_update.html', {
            'user_staff_details': user_staff_details,
            'tournaments': tournaments,
            'teams': teams,
        }
    )

async def upload_update_success(request):
    user_staff_details = request.user_staff_details

    results_created_players = await get_session_item(request, 'results_created_players')
    results_created_update_tournament_players = await get_session_item(request, 'results_created_update_tournament_players')

    tournament_players_created = []
    tournament_players_updated = []

    requests_to_make = {}
    if results_created_players:
        player_ids = [ str(player['id']) for player in results_created_players ]
        requests_to_make['players_created'] = (
            f'{ API_BASE_URL }/players/',
            {'pid': player_ids},
        )
    else:
        players_created = []

    if results_created_update_tournament_players:
        if results_created_update_tournament_players['created'] != []:
            tournament_player_ids = [ str(tp['id']) for tp in results_created_update_tournament_players['created'] ]
            requests_to_make['tournament_players_created'] = (
                f'{ API_BASE_URL }/tournament_players/',
                {'tpid': tournament_player_ids},
            )

        if results_created_update_tournament_players['updated'] != []:
            tournament_player_ids = [ str(tp['id']) for tp in results_created_update_tournament_players['updated'] ]
            requests_to_make['tournament_players_updated'] = (
                f'{ API_BASE_URL }/tournament_players/',
                {'tpid': tournament_player_ids},
            )

    tournament_players_created = []
    tournament_players_updated = []
    if requests_to_make:
        async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
            names = list(requests_to_make)
            responses = await asyncio.gather(*(
                client.get(
                    requests_to_make[name][0],
                    params=requests_to_make[name][1],
                )
                for name in names
            ))
        for name, response in zip(names, responses):
            response.raise_for_status()
            if name == 'players_created':
                players_created = response.json()
            elif name == 'tournament_players_created':
                tournament_players_created = response.json()
            else:
                tournament_players_updated = response.json()

    if not players_created and not tournament_players_created and not tournament_players_updated:
        return HttpResponseRedirect('/upload/')

    return await render_async(request, 'upload_update_success.html', {
            'user_staff_details': user_staff_details,
            'players_created': players_created,
            'tournament_players_created': tournament_players_created,
            'tournament_players_updated': tournament_players_updated,
        }
    )

async def download_upload_template(request):
    user_staff_details = await get_user_staff_details(request)

    if not user_staff_details['user'] or not user_staff_details['user']['is_staff']:
        return HttpResponseRedirect('/')
    elif user_staff_details['refresh_required']:
        return HttpResponseRedirect('/refresh/')
    else:
        pass

    try:
        template_headers = await get_session_item(request, 'template_headers')
    except:
        return HttpResponseRedirect('/upload/')

    if template_headers:
        response = HttpResponse(
            content_type='text/csv',
        )
        
        response['Content-Disposition'] = 'attachment; filename="tournament_player_upload_template.csv"'
        writer = csv.writer(response)
        writer.writerow(template_headers)

        return response
    
    else:
        return HttpResponseRedirect('/upload/')
