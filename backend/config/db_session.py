"""Per-connection Postgres settings for the web process.

``statement_timeout`` caps how long one query may hold a connection. Without it
a single runaway query (a bad admin filter, a missing index after a migration)
keeps a gunicorn thread and a pooler slot until it finishes, and a handful of
them take the API down for everyone.

It is set with ``SET`` when Django opens a connection, not as a libpq
``options`` startup parameter, because the Supabase pooler does not pass every
startup parameter through. It applies to the WEB process only (``wsgi.py``
turns it on): ``manage.py release`` runs migrations and the full content seed,
whose statements legitimately run for minutes.
"""

from __future__ import annotations

import os

from django.db.backends.signals import connection_created

ENV_FLAG = "OCHORUS_WEB_PROCESS"


def statement_timeout_ms() -> int:
    """The cap in ms, or 0 for none. ``DB_STATEMENT_TIMEOUT_MS`` overrides it."""
    if os.environ.get(ENV_FLAG) != "1":
        return 0
    try:
        return max(0, int(os.environ.get("DB_STATEMENT_TIMEOUT_MS", "30000")))
    except ValueError:
        return 30000


def _apply(sender, connection, **kwargs):
    if connection.vendor != "postgresql":
        return
    ms = statement_timeout_ms()
    if ms:
        with connection.cursor() as cursor:
            cursor.execute("SET statement_timeout = %s", [ms])


def install() -> None:
    connection_created.connect(_apply, dispatch_uid="ochorus-statement-timeout")
