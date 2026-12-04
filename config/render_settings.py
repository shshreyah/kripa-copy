"""Render settings for the Kripa website and IMS."""

import os

import dj_database_url
from django.conf.global_settings import STORAGES as DEFAULT_STORAGES
from django.core.exceptions import ImproperlyConfigured

os.environ["DJANGO_DEBUG"] = "false"
render_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")
if render_host:
    hosts = os.environ.get("DJANGO_ALLOWED_HOSTS", "").strip()
    os.environ["DJANGO_ALLOWED_HOSTS"] = ",".join(filter(None, (hosts, render_host)))

from .settings import *  # noqa: E402,F403

database_url = required_env("DATABASE_URL")
database = dj_database_url.parse(database_url, ssl_require=True, conn_max_age=60)
if database["ENGINE"] != "django.db.backends.postgresql":
    raise ImproperlyConfigured("Use a PostgreSQL connection string for DATABASE_URL on Render.")
database["CONN_HEALTH_CHECKS"] = True
DATABASES = {"default": database}

MIDDLEWARE = list(MIDDLEWARE)
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
STORAGES = {
    **globals().get("STORAGES", DEFAULT_STORAGES),
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
