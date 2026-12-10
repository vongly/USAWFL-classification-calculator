from django.urls import path

from .views import (
    auth_views,
    main_views,
    upload_views,
    stats_views,
)

urlpatterns = [
	path('refresh/', auth_views.refresh_token, name='refresh_token'),

	path('login/', auth_views.login, name='login'),
	path('logout/', auth_views.logout, name='logout'),
	path('admin-link/', auth_views.admin_link, name='admin_link'),
	path('player-stats/record/', main_views.create_player_stat, name='create_player_stat'),

	path('upload/', upload_views.upload_update, name='upload'),
	path('upload/success/', upload_views.upload_update_success, name='upload_success'),
	path('upload/template/', upload_views.download_upload_template, name='upload_template'),

	path('stats/', stats_views.stats, name='stats'),

	path('', main_views.home, name='home'),
	path('tournament/', main_views.tournament_list, name='tournament_list'),
	path(
		'tournament/<slug:tournament_slug>/',
		main_views.tournament_teams,
		name='tournament_teams',
	),
	path(
		'tournament/<slug:tournament_slug>/<slug:team_slug>/',
		main_views.tournament_team_players,
		name='tournament_team_players',
	),
]
