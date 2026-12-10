import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[0]

ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS").split(",")
DEBUG_SETTING = os.environ.get("DEBUG_SETTING", "False").lower() == "true"
DJANGO_SECRET = os.environ.get("DJANGO_SECRET")

API_KEY = os.environ.get("API_KEY")
API_BASE_URL = os.environ.get("API_BASE_URL")
API_BASE_URL_EXTERNAL = os.environ.get("API_BASE_URL_EXTERNAL")

TOKEN_NAME = os.environ.get("TOKEN_NAME")

FRONTEND_BASE_URL = os.environ.get("FRONTEND_BASE_URL")
FRONTEND_BASE_URL_EXTERNAL = os.environ.get("FRONTEND_BASE_URL_EXTERNAL")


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

POSTGRES_NAME_TEST = os.environ.get("POSTGRES_NAME_TEST")
POSTGRES_USER_TEST = os.environ.get("POSTGRES_USER_TEST")
POSTGRES_PASSWORD_TEST = os.environ.get("POSTGRES_PASSWORD_TEST")
POSTGRES_HOST_TEST = os.environ.get("POSTGRES_HOST_TEST")
POSTGRES_PORT_TEST = os.environ.get("POSTGRES_PORT_TEST")

API_HEALTHCHECK_URL = os.environ.get("API_HEALTHCHECK_URL")
