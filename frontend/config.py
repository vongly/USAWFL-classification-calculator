import os
from pathlib import Path
import httpx

BASE_DIR = Path(__file__).resolve().parents[0]

ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS").split(",")
DEBUG_SETTING = os.environ.get("DEBUG_SETTING", "False").lower() == "true"
DJANGO_SECRET = os.environ.get("DJANGO_SECRET")

API_KEY = os.environ.get("API_KEY")
API_BASE_URL = os.environ.get("API_BASE_URL")
API_BASE_URL_EXTERNAL = os.environ.get("API_BASE_URL_EXTERNAL")
API_TIMEOUT = httpx.Timeout(15.0, connect=2.0)

FRONTEND_BASE_URL_EXTERNAL = os.environ.get("FRONTEND_BASE_URL_EXTERNAL")

TOKEN_NAME = os.environ.get("TOKEN_NAME")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_NAME"),
        "USER": os.environ.get("POSTGRES_USER"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD"),
        "HOST": os.environ.get("POSTGRES_HOST"),
        "PORT": os.environ.get("POSTGRES_PORT"),
    }
}
