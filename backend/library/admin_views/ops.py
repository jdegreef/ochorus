"""Admin dashboard API — operations on System status: what is waiting to deploy,
the open pull requests, and the chores only the founder can do.

Three questions that used to need GitHub, Render or a thread search:

* **Waiting to deploy.** Render deploys only when the deploy train runs
  (``.github/workflows/deploy-train.yml``, three times a day), so a merge is
  not a release. This compares the commit this API runs (``RELEASE_COMMIT``)
  with main's tip and lists what is in between, says when the next train
  leaves, and lets a super admin start the train now.
* **Open pull requests.** Each open PR with its required check
  (``test-and-build``) and whether auto-merge is on, so a red or conflicted
  translation PR is seen from the admin. Read-only: nothing merges from here.
* **Owed chores.** The setup steps outside the code (``library.chores``),
  ticked automatically where a setting shows it, by hand otherwise.

GitHub reads go through ``admin_cache.read_through`` (two minutes fresh, last
good read on failure), like the job queue.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import requests
from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import AdminCapability, AdminVerb
from accounts.permissions import IsAdminEmail, requires

from .. import chores
from ..admin_cache import forget, read_through
from ..audit import AdminAudited
from ..models import AdminAction
from .jobs import GITHUB_API, get_all, github_headers

#: The train's cron (deploy-train.yml): minute 5 of these UTC hours. Kept here
#: by hand; ``tests_admin_ops`` reads the workflow and fails if they drift.
TRAIN_HOURS_UTC = (6, 13, 21)
TRAIN_MINUTE = 5
TRAIN_WORKFLOW = "deploy-train.yml"
#: The one check branch protection requires on main.
REQUIRED_CHECK = "test-and-build"
CACHE_SECONDS = 120
DEPLOY_KEY = "github:pending-deploy"
PRS_KEY = "github:open-prs-checks"
#: How many commits the pending list shows; the count is always whole.
SHOWN_COMMITS = 40
#: PRs whose checks are looked up (one call each); older ones list without.
CHECKED_PRS = 40


def next_train(now: datetime) -> datetime:
    """When the deploy train next leaves, after ``now``."""
    now = now.astimezone(UTC)
    for day in (0, 1):
        base = (now + timedelta(days=day)).replace(second=0, microsecond=0)
        for hour in TRAIN_HOURS_UTC:
            at = base.replace(hour=hour, minute=TRAIN_MINUTE)
            if at > now:
                return at
    raise AssertionError("unreachable: a train leaves every day")


def _repo(path: str) -> str:
    return f"{GITHUB_API}/repos/{settings.GITHUB_TRANSLATION_REPO}{path}"


def _pending(live: str) -> dict:
    """main's tip and the commits after ``live``. Raises RequestException."""
    r = requests.get(
        _repo(f"/compare/{live}...main"), headers=github_headers(), timeout=20
    )
    r.raise_for_status()
    data = r.json()
    commits = data.get("commits") or []
    return {
        "main_commit": (commits[-1]["sha"] if commits else live),
        "ahead_by": data.get("ahead_by", len(commits)),
        "commits": [
            {
                "sha": c["sha"],
                "title": (c.get("commit", {}).get("message") or "").split("\n", 1)[0],
                "at": (c.get("commit", {}).get("committer") or {}).get("date", ""),
                "url": c.get("html_url", ""),
            }
            # Newest first, as people read a changelog.
            for c in reversed(commits[-SHOWN_COMMITS:])
        ],
    }


@requires(AdminCapability.REPORTING, verb=AdminVerb.VIEW)
class AdminPendingDeployView(APIView):
    """GET what is merged but not live, and when the next train leaves."""

    def get(self, request):
        now = timezone.now()
        live = settings.RELEASE_COMMIT
        body = {
            "live_commit": live,
            "next_train_at": next_train(now),
            "deploy_train": bool(settings.DEPLOY_TRAIN),
            "can_deploy": bool(settings.GITHUB_DEPLOY_TOKEN)
            and request_is_super(request),
            "github": "off",
            "ahead_by": None,
            "main_commit": "",
            "commits": [],
        }
        if not live or not settings.GITHUB_TRANSLATION_TOKEN:
            return Response(body)
        if request.query_params.get("refresh") in ("1", "true", "yes"):
            forget(f"{DEPLOY_KEY}:{live}")
        try:
            read = read_through(
                f"{DEPLOY_KEY}:{live}",
                lambda: _pending(live),
                fresh_seconds=CACHE_SECONDS,
            )
        except requests.RequestException:
            return Response({**body, "github": "down"})
        return Response(
            {
                **body,
                **read.value,
                "github": "stale" if read.stale else "ok",
                "read_at": read.read_at,
            }
        )


def request_is_super(request) -> bool:
    return IsAdminEmail().has_permission(request, None)


class AdminDeployNowView(AdminAudited, APIView):
    """POST: start the deploy train now (super admins only).

    The train itself decides what ships: the newest commit whose
    ``test-and-build`` passed, never over a deploy that is still running, and
    nothing at all when nothing deployable changed (``force`` overrides only
    that last rule). So this button can't ship a red commit or stack deploys.
    """

    permission_classes = [IsAdminEmail]
    audit_action = AdminAction.Action.DEPLOY_NOW

    def audit_entry(self, request, response):
        return "deploy-train", {
            "force": bool(request.data.get("force")),
            "ok": response.status_code < 400,
        }

    def post(self, request):
        if not settings.GITHUB_DEPLOY_TOKEN:
            return Response(
                {
                    "detail": "No GITHUB_DEPLOY_TOKEN is set, so the train can't be started from here."
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        force = bool(request.data.get("force"))
        try:
            r = requests.post(
                _repo(f"/actions/workflows/{TRAIN_WORKFLOW}/dispatches"),
                json={"ref": "main", "inputs": {"force": force}},
                headers={
                    "Authorization": f"Bearer {settings.GITHUB_DEPLOY_TOKEN}",
                    "Accept": "application/vnd.github+json",
                },
                timeout=20,
            )
        except requests.RequestException:
            return Response(
                {"detail": "couldn't reach GitHub — try again shortly."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        if not r.ok:
            # 403/404: the token lacks `actions: write`.
            return Response(
                {"detail": f"GitHub refused the dispatch ({r.status_code})."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(
            {
                "started": True,
                "detail": "The deploy train is starting. The API deploys first, then the site "
                "rebuilds (20 to 70 minutes).",
            }
        )


def _check_state(sha: str) -> str:
    """``passing``, ``failing``, ``running`` or ``none`` for the required check."""
    r = requests.get(
        _repo(f"/commits/{sha}/check-runs"),
        headers=github_headers(),
        params={"check_name": REQUIRED_CHECK, "per_page": 5},
        timeout=15,
    )
    r.raise_for_status()
    runs = r.json().get("check_runs") or []
    if not runs:
        return "none"
    run = max(runs, key=lambda c: c.get("started_at") or "")
    if run.get("status") != "completed":
        return "running"
    return (
        "passing"
        if run.get("conclusion") in ("success", "neutral", "skipped")
        else "failing"
    )


def _open_prs() -> list[dict]:
    """Every open PR, newest first, the newest ``CHECKED_PRS`` with their
    required check. Raises RequestException."""
    pulls = get_all("/pulls", {"state": "open", "sort": "created", "direction": "desc"})
    out = []
    for i, pr in enumerate(pulls):
        sha = (pr.get("head") or {}).get("sha", "")
        check = None
        if i < CHECKED_PRS and sha:
            try:
                check = _check_state(sha)
            except requests.RequestException:
                check = None
        body = pr.get("body") or ""
        out.append(
            {
                "number": pr.get("number"),
                "title": pr.get("title") or "",
                "url": pr.get("html_url", ""),
                "author": (pr.get("user") or {}).get("login", ""),
                "draft": bool(pr.get("draft")),
                "auto_merge": pr.get("auto_merge") is not None,
                "created_at": pr.get("created_at", ""),
                "check": check,
                # How many queue jobs it closes: the worker lists each job's
                # title line in the body (translation-worker playbook).
                "jobs": sum(
                    1
                    for line in body.splitlines()
                    if line.strip().startswith("[translation] ")
                ),
            }
        )
    return out


@requires(AdminCapability.REPORTING, verb=AdminVerb.VIEW)
class AdminOpenPRsView(APIView):
    """GET the open pull requests with their required check."""

    def get(self, request):
        if not settings.GITHUB_TRANSLATION_TOKEN:
            return Response({"configured": False, "prs": []})
        if request.query_params.get("refresh") in ("1", "true", "yes"):
            forget(PRS_KEY)
        try:
            read = read_through(PRS_KEY, _open_prs, fresh_seconds=CACHE_SECONDS)
        except requests.RequestException:
            return Response(
                {"detail": "GitHub is unreachable — try again shortly."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(
            {
                "configured": True,
                "prs": read.value,
                "read_at": read.read_at,
                "stale": read.stale,
                "required_check": REQUIRED_CHECK,
            }
        )


@requires(
    AdminCapability.REPORTING,
    verbs={"GET": AdminVerb.VIEW, "POST": AdminVerb.APPROVE},
)
class AdminChoresView(AdminAudited, APIView):
    """GET the owed chores with their state; POST ``{"id", "done"}`` to tick or
    untick one that the site can't check for itself.

    The POST is further limited to super admins: these are the owner's chores.
    """

    audit_action = AdminAction.Action.CHORE_MARK

    def audit_entry(self, request, response):
        return f"chore:{request.data.get('id', '')}", {
            "done": bool(request.data.get("done"))
        }

    def get(self, request):
        return Response({"chores": chores.report()})

    def post(self, request):
        if not request_is_super(request):
            return Response(
                {"detail": "Only a super admin can tick chores."}, status=403
            )
        chore = chores.by_id(str(request.data.get("id", "")))
        if chore is None:
            return Response({"detail": "no such chore."}, status=404)
        if chore.detect is not None:
            return Response(
                {
                    "detail": "the site checks this one itself; it can't be ticked by hand."
                },
                status=409,
            )
        # The audit row IS the record (``chores.manual_state`` reads it back).
        return Response({"id": chore.id, "done": bool(request.data.get("done"))})
