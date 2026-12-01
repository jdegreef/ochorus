#!/bin/sh
# The API's web process (Dockerfile CMD). Sizing is explained in the Dockerfile.
#
# Zero-downtime handover. On a deploy Render starts the new instance, waits for
# its health check, moves traffic over and sends SIGTERM to the old one. Left
# to itself gunicorn closes its listening socket the moment SIGTERM lands, so
# a request the router was still sending to the old instance got a 502 (93 of
# them in the 2026-11-29 20:20 PT hour, around a deploy). So on SIGTERM this
# keeps serving for SHUTDOWN_DRAIN_SECONDS, then asks gunicorn for its normal
# graceful stop, which finishes in-flight requests for up to --graceful-timeout.
# Drain + graceful stays under the shutdown delay render.yaml gives Render
# (maxShutdownDelaySeconds: 45), after which it would SIGKILL.
#
# WEB_CONCURRENCY: gunicorn worker processes, 1 on the 512 MB Starter plan
# (two were OOM-killed under the web build's crawl). Raise it only with the
# plan; see the Dockerfile.
set -u

uv run gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers "${WEB_CONCURRENCY:-1}" --threads 4 \
    --timeout 120 --graceful-timeout "${GRACEFUL_TIMEOUT:-25}" \
    --max-requests 500 --max-requests-jitter 100 &
pid=$!

drain() {
    sleep "${SHUTDOWN_DRAIN_SECONDS:-10}"
    kill -TERM "$pid" 2>/dev/null
}
trap drain TERM INT

# A trapped signal interrupts `wait`; the second one waits for gunicorn's exit
# and returns its status.
wait "$pid"
wait "$pid"
