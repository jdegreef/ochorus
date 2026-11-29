"""One id per request, on the response and on every log line it writes.

Without it a 500 in the Render log, the Sentry event for it and the reader's
"it broke at 14:32" cannot be tied together. The id comes from the edge when it
sends one (Render and Cloudflare both forward ``X-Request-ID``), else it is
made here; it goes back as the ``X-Request-ID`` response header, onto every log
record through :class:`RequestIdFilter`, and onto the Sentry scope as a tag.
"""

from __future__ import annotations

import contextvars
import logging
import re
import uuid

_current: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id", default="-"
)

#: What an incoming id may look like. Anything else is replaced, so a client
#: cannot write arbitrary text into our logs or response headers.
_SAFE = re.compile(r"^[A-Za-z0-9._:-]{8,64}$")

HEADER = "X-Request-ID"


def current_request_id() -> str:
    return _current.get()


class RequestIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming = request.META.get("HTTP_X_REQUEST_ID", "")
        rid = incoming if _SAFE.match(incoming) else uuid.uuid4().hex
        request.request_id = rid
        # Not reset when the chain returns: Django logs a 4xx/5xx (django.request)
        # AFTER the middleware chain, and that line is the one most worth
        # tagging. Each request sets its own id first thing, and each gunicorn
        # thread has its own context, so the value never crosses requests.
        _current.set(rid)
        try:
            import sentry_sdk

            sentry_sdk.set_tag("request_id", rid)
        except ImportError:  # pragma: no cover - sentry is a dependency
            pass
        response = self.get_response(request)
        response[HEADER] = rid
        return response


class RequestIdFilter(logging.Filter):
    """Stamps ``record.request_id`` so a formatter can print it."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = _current.get()
        return True
