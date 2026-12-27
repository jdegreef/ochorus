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
# --keep-alive 120: Render's edge proxy pools connections to this instance and
# reuses an idle one for up to ~120 s, but gunicorn's default closes an idle
# keep-alive connection after 2 s. A request the proxy sends on a connection
# gunicorn is closing at that instant gets a reset, which Render answers as a
# 502 ("connection reset by peer"). The more traffic, the more of those races,
# so they piled up during the web build's crawl: on 2026-11-30 the 140 502s of
# the 2:15 PM PT hour and the 63 of the 11:15 PM hour fell in the last stretch
# of a web build, after the API handover had finished. Render's guidance is to
# keep idle connections open for 120 s (render.com/tutorials, "runtime errors").
# The gthread worker parks idle keep-alive sockets in a poller, so they hold
# no thread.
#
# WEB_CONCURRENCY: gunicorn worker processes, 2 on Standard (render.yaml), 1 on Starter
# (two were OOM-killed under the web build's crawl). Raise it only with the
# plan; see the Dockerfile.
set -u

uv run gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers "${WEB_CONCURRENCY:-1}" --threads 4 \
    --timeout 120 --keep-alive "${GUNICORN_KEEP_ALIVE:-120}" --graceful-timeout "${GRACEFUL_TIMEOUT:-25}" \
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
