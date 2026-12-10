import sys

sys.path.append('../')
from frontend.config import (
    BASE_DIR,
    DJANGO_SECRET, 
    ALLOWED_HOSTS, 
    DEBUG_SETTING,
    FRONTEND_BASE_URL_EXTERNAL,
    API_BASE_URL_EXTERNAL,
)

BASE_DIR = BASE_DIR

SECRET_KEY = DJANGO_SECRET
DEBUG = DEBUG_SETTING
APPEND_SLASH = True
ALLOWED_HOSTS = ALLOWED_HOSTS

CSRF_TRUSTED_ORIGINS = [
    FRONTEND_BASE_URL_EXTERNAL,
    API_BASE_URL_EXTERNAL,
]

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SESSION_ENGINE = 'django.contrib.sessions.backends.signed_cookies'

INSTALLED_APPS = [
    'classification_calculator',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'utils.middleware.UserStaffDetailsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'app.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
            ],
        },
    },
]

ASGI_APPLICATION = 'app.asgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.dummy',
    }
}

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'tournament-cache',
    }
}

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True


