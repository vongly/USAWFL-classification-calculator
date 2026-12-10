
from django.urls import path

from .views import (
    player_stat_views,
    player_views,
    stat_views,
    team_views,
    token_views,
    tournament_player_views,
    tournament_views,
    user_views,
)
from rest_framework.urlpatterns import format_suffix_patterns
from rest_framework_simplejwt.views import TokenRefreshView


urlpatterns = [
    #   Token Refresh
    path('token/', token_views.MyTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    #   User Model
    path('user/<int:id>', user_views.UserViewSet.as_view(), name='user-detail'),

    #   Tournaments
    path('tournaments/', tournament_views.TournamentList.as_view(), name='tournament-list'),
    path(
        'tournaments/<slug:slug>/',
        tournament_views.TournamentRecord.as_view(),
        name='tournament-detail',
    ),

    #   Teams
    path('teams/', team_views.TeamList.as_view(), name='team-list'),
    path('teams/<slug:slug>/', team_views.TeamRecord.as_view(), name='team-detail'),

    #   Players
    path('players/', player_views.PlayerList.as_view(), name='player-list'),
    path('veterans/', player_views.VeteranList.as_view(), name='veteran-list'),

    #   TournamentPlayers
    path(
        'tournament_players/',
        tournament_player_views.TournamentPlayerList.as_view(),
        name='tournament-player-list',
    ),

    #   TournamentPlayers - specific upload/update view
    path(
        'create_update/tournament_players/',
        tournament_player_views.TournamentPlayerCreateUpdate.as_view(),
        name='tournament-player-create-update',
    ),

    #   Stats
    path('stats/', stat_views.StatList.as_view(), name='stat-list'),
    path('stats/<slug:slug>/', stat_views.StatDetail.as_view(), name='stat-detail'),

    #   PlayerStats
    path('player_stats/', player_stat_views.PlayerStatList.as_view(), name='player-stat-list'),
]
urlpatterns = format_suffix_patterns(urlpatterns)
