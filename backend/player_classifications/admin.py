from django.contrib import admin
from backend.config import FRONTEND_BASE_URL_EXTERNAL
from . import models

admin.site.site_url = FRONTEND_BASE_URL_EXTERNAL or "/"

admin.site.register(models.Tournament)
admin.site.register(models.Team)
admin.site.register(models.Player)
admin.site.register(models.Veteran)
admin.site.register(models.TournamentPlayer)
admin.site.register(models.Stat)
admin.site.register(models.PlayerStat)
