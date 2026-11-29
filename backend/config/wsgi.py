"""WSGI config for Ochorus."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
# Marks the serving process, so per-request database limits (config/db_session)
# apply here and not to `manage.py release`, whose migrations and seed run long.
os.environ.setdefault("OCHORUS_WEB_PROCESS", "1")

application = get_wsgi_application()
