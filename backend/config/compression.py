"""Compress the API's responses (gzip), except where compression could leak a secret.

Nothing compressed the API's JSON before this: WhiteNoise compresses only the
static files it serves, and Django's GZipMiddleware was not installed. A chapter
or sermon body is the bulk of what a reader downloads, and that HTML-in-JSON
shrinks to about a quarter, which matters most on the slow mobile networks many
readers use. The web build asks for identity encoding (frontend
hooks.server.ts: Node's fetch crashed the prerender on gzip bodies). If Render's proxy was already compressing, nothing changes: the
proxy passes an encoded response through as it is.

BREACH, the reason Django leaves compression opt-in: a response that carries a
secret AND reflects attacker-chosen text lets the attacker guess the secret byte
by byte from the compressed size. The reader API carries no secrets in its
bodies (the Supabase token lives in the client and travels only as a request
header), but the Django admin's HTML embeds a CSRF token on every form. So the
admin is never compressed, and nor is the admin dashboard's API
(/api/admin/...), whose JSON holds readers' email addresses next to search
text the caller chose. Django's own middleware also randomises the gzip
filename field to blunt the attack; this keeps that.

Three admin endpoints ARE compressed (:data:`COMPRESSED_ADMIN_PATHS`): the
coverage matrix, the dashboard stats and Engagement. They are the admin's
largest bodies (the matrix is every work × every language, hundreds of KB),
and they hold neither half of the attack: no secret and no reader data (titles,
slugs and aggregate counts only, never an identity), and no caller-chosen text
(their only parameters are validated against fixed choices). An endpoint joins
that list only if both stay true.
"""

from __future__ import annotations

from django.middleware.gzip import GZipMiddleware

# Paths whose responses can hold a secret: a CSRF token in a Django admin form,
# or private reader data in the admin dashboard's API.
UNCOMPRESSED_PREFIXES = ("/admin/", "/api/admin/")

#: Admin API paths that carry neither a secret nor caller-chosen text, so are
#: safe to compress (see the module docstring). Exact paths, not prefixes.
COMPRESSED_ADMIN_PATHS = frozenset(
    {
        "/api/admin/coverage/",
        "/api/admin/stats/",
        "/api/admin/engagement/",
    }
)


class ApiGZipMiddleware(GZipMiddleware):
    def process_response(self, request, response):
        if (
            request.path.startswith(UNCOMPRESSED_PREFIXES)
            and request.path not in COMPRESSED_ADMIN_PATHS
        ):
            return response
        return super().process_response(request, response)
