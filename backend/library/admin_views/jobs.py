"""Admin dashboard API — the translation job queue (buttons → GitHub issues).

The per-language "Next to work on" lists get a Translate button; pressing it
files a GitHub issue (label ``translation-job``) that a Claude Code worker
session processes one at a time (see ``.claude/skills/translation-worker``).

GitHub is the queue deliberately: prod holds no Anthropic credentials
(translations are produced off-server and ship as data, per the pipeline's
founding rule), and the worker sessions can reach GitHub but not this API —
issues are the one surface both sides share. State is derived, not stored:
queued = open issue, in progress = ``in-progress`` label, done = the worker
closed the issue (and the item leaves the todo list once its translation
deploys via the seed_* release steps).

Requires ``GITHUB_TRANSLATION_TOKEN`` (a repo-scoped token) in the environment;
without it GET reports ``configured: false`` and POST explains what's missing.
"""

from __future__ import annotations

import json
import os
import re

import requests
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import AdminCapability, AdminVerb
from accounts.permissions import allowed_languages, may_queue_translations, requires

from ..admin_cache import forget
from ..audit import AdminAudited
from ..corrections import COPYRIGHT_BLOCKED_SLUGS, RETIRED_BOOKS
from ..job_status import cached_translation_jobs, forget_queue
from ..languages import entry as language_entry
from ..languages import known_codes
from ..models import (
    AdminAction,
    Article,
    Author,
    AuthorTranslation,
    Book,
    Plan,
    Sermon,
    Topic,
    TopicTranslation,
)

# Env-overridable so local dev / tests can point at a mock GitHub.
GITHUB_API = os.getenv("GITHUB_API_BASE", "https://api.github.com")
LABEL = "translation-job"
IN_PROGRESS_LABEL = "in-progress"
#: A job the worker takes before older ones (translation-worker, step 1).
URGENT_LABEL = "priority:urgent"
#: A batch id groups jobs filed together, so a worker ships them as PRs of
#: ``per_pr`` items instead of one PR each (the founder's standing batch sizes).
_BATCH_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,47}")
#: The worker note is instructions for one job (Bible choice, verses kept on
#: purpose) — short, and plain text in the issue body.
NOTE_MAX = 500
PER_PR_MAX = 30
# The job's JSON block in the issue body — what the worker reads.
_BODY_JSON_RE = re.compile(r"```json\n(\{.*?\})\n```", re.S)
# Every content type the queue can enqueue. Each ships through its own delivery
# vehicle once translated (see ``_JOB_GUIDANCE``); the worker skill picks the
# right one from the job type.
JOB_TYPES = ("book", "sermon", "plan", "bio", "topic", "article")

# Deterministic issue title — it is the job's identity (duplicate-press guard)
# and what the worker parses, so both ends share this exact shape.
_TITLE_RE = re.compile(
    r"^\[translation\] (book|sermon|plan|bio|topic|article):([a-z0-9-]+) -> ([a-z-]{2,10})$"
)

# How each translated type is delivered — appended to the issue body so the
# worker session knows which pipeline ships it.
_JOB_GUIDANCE = {
    "book": "Produces an `ai_unreviewed` book translation shipped via the normal PR flow.",
    "sermon": "Produces an `ai_unreviewed` sermon translation shipped via the normal PR flow.",
    "plan": (
        "Ships as a localized `Plan` + `PlanDay` rows for this language "
        "(the `seed_plans` release step upserts them from the plan definition)."
    ),
    "bio": (
        "Ships as an `ai_unreviewed` long-form biography under "
        "`library/migrations/data/author_bios_<language>/` (`<slug>.short.txt` + "
        "`<slug>.html`); the `seed_author_translations` release step upserts it."
    ),
    "topic": (
        "Ships as an entry in `library/data/topic_translations/<language>.json` (run "
        "`manage.py translate_topic --language <language>`, which writes the file "
        "directly); the `seed_topics` release step upserts it. Topic prose "
        "has NO English fallback — an untranslated shelf is hidden in that "
        "language rather than shown in English — so every topic must be covered."
    ),
    "article": (
        "Produces an `ai_unreviewed` article translation shipped as one new file "
        "`library/fixtures/content/articles/<slug>.<language>.json` (a single "
        "`library.article` row, natural-key format); the `seed_articles` release "
        "step upserts it. No author byline, no chapters."
    ),
}


def job_title(type_: str, slug: str, language: str) -> str:
    return f"[translation] {type_}:{slug} -> {language}"


def _resolve_source(type_: str, slug: str, language: str):
    """Look up the English source for a job and whether it's already translated.

    Returns ``(title, byline, exists_in_language)`` where ``byline`` is the
    author's name (or None for authorless plans), or ``None`` when there is no
    English source to translate. Each type has its own home: books/sermons are
    per-language rows; a plan is a per-language row too; a long-form bio lives
    on ``Author.bio_html`` with translations in ``AuthorTranslation``.
    """
    if type_ in ("book", "sermon"):
        model = Book if type_ == "book" else Sermon
        src = model.objects.filter(slug=slug, language="en").select_related("author").first()
        if src is None:
            return None
        exists = model.objects.filter(slug=slug, language=language).exists()
        return src.title, src.author.name, exists
    if type_ == "plan":
        src = Plan.objects.filter(slug=slug, language="en").first()
        if src is None:
            return None
        exists = Plan.objects.filter(slug=slug, language=language).exists()
        return src.title, None, exists
    if type_ == "bio":
        author = Author.objects.filter(slug=slug).exclude(bio_html="").first()
        if author is None:
            return None
        exists = (
            AuthorTranslation.objects.filter(author__slug=slug, language=language)
            .exclude(bio_html="")
            .exists()
        )
        return f"the biography of {author.name}", author.name, exists
    if type_ == "topic":
        topic = Topic.objects.filter(slug=slug, is_published=True).first()
        if topic is None:
            return None
        # A shelf counts as translated once it has a TITLE: that is what makes it
        # visible in the language at all (Topic.is_translated_into), and the
        # description is translated in the same call.
        exists = (
            TopicTranslation.objects.filter(topic__slug=slug, language=language)
            .exclude(title="")
            .exists()
        )
        return f"the {topic.title} shelf", None, exists
    if type_ == "article":
        # Like a plan: a per-language row on one slug, and authorless — so the
        # byline is None. The headline lives on ``h1`` (an article has no title).
        src = Article.objects.filter(slug=slug, language="en").first()
        if src is None:
            return None
        exists = Article.objects.filter(slug=slug, language=language).exists()
        return src.h1, None, exists
    return None


def github_headers() -> dict:
    return {
        "Authorization": f"Bearer {settings.GITHUB_TRANSLATION_TOKEN}",
        "Accept": "application/vnd.github+json",
    }


def file_issue(title: str, body: str, labels: tuple[str, ...] = ()) -> dict:
    """File one job issue (label ``translation-job``, plus ``labels``) and return
    GitHub's issue JSON. Raises requests.RequestException upstream."""
    r = requests.post(
        f"{GITHUB_API}/repos/{settings.GITHUB_TRANSLATION_REPO}/issues",
        headers=github_headers(),
        json={"title": title, "body": body, "labels": [LABEL, *labels]},
        timeout=15,
    )
    r.raise_for_status()
    return r.json()


def _issue_to_job(issue: dict) -> dict | None:
    """Parse a GitHub issue into a job dict; None if it isn't a job issue."""
    m = _TITLE_RE.match(issue.get("title", ""))
    if not m:
        return None
    labels = {lbl.get("name", "") for lbl in issue.get("labels", [])}
    spec = body_spec(issue.get("body") or "")
    return {
        "type": m.group(1),
        "slug": m.group(2),
        "language": m.group(3),
        "url": issue.get("html_url", ""),
        "number": issue.get("number"),
        "state": "in_progress" if IN_PROGRESS_LABEL in labels else "queued",
        "priority": "urgent" if URGENT_LABEL in labels else "normal",
        "batch": spec.get("batch") or "",
        "per_pr": spec.get("per_pr"),
        "created_at": issue.get("created_at", ""),
        # When the issue last moved — the claim's age, for the stalled rule.
        "updated_at": issue.get("updated_at", ""),
    }


def body_spec(body: str) -> dict:
    """The job's JSON block from an issue body; {} when it has none or it doesn't
    parse (older issues carry only type/slug/language)."""
    m = _BODY_JSON_RE.search(body)
    if not m:
        return {}
    try:
        spec = json.loads(m.group(1))
    except ValueError:
        return {}
    return spec if isinstance(spec, dict) else {}


def batch_options(data) -> tuple[dict, str | None]:
    """The optional batch fields of a POST — ``priority``, ``batch``, ``per_pr``,
    ``note`` — validated; returns (options, error)."""
    priority = str(data.get("priority") or "normal").strip().lower()
    if priority not in ("normal", "urgent"):
        return {}, "priority must be 'normal' or 'urgent'."
    batch = str(data.get("batch") or "").strip().lower()
    if batch and not _BATCH_RE.fullmatch(batch):
        return {}, "batch must be lowercase letters, digits and hyphens (48 at most)."
    per_pr = data.get("per_pr")
    if per_pr in (None, ""):
        per_pr = None
    else:
        try:
            per_pr = int(per_pr)
        except (TypeError, ValueError):
            return {}, "per_pr must be a whole number."
        if not 1 <= per_pr <= PER_PR_MAX:
            return {}, f"per_pr must be between 1 and {PER_PR_MAX}."
    note = " ".join(str(data.get("note") or "").split())
    if len(note) > NOTE_MAX:
        return {}, f"note must be {NOTE_MAX} characters or fewer."
    return {"priority": priority, "batch": batch, "per_pr": per_pr, "note": note}, None


# GitHub caps an issues page at 100, so one request is one page of the queue.
_PAGE_SIZE = 100
# A stop, not a limit: 2000 open jobs means something upstream is wrong, and a
# loop that keeps asking is worse than a short answer.
_MAX_PAGES = 20


def _list_open_jobs() -> list[dict]:
    """EVERY open job issue, oldest first. Raises requests.RequestException upstream.

    Every page, not the first one. This read backs the duplicate-press guard in
    ``post`` below, and while it fetched a single page that guard silently went
    blind the moment the queue passed a hundred: ``direction: asc`` makes page
    one the hundred OLDEST open jobs, so the newest job — the one a second press
    is actually about to re-file — was precisely the one outside the window.
    On 2026-09-06 the queue stood at 107 before the evening's filing began, and
    31 issues were filed for 17 distinct jobs; ``book:absolute-surrender -> es``
    got three. The guard's logic was right the whole time; it was reading a
    truncated queue.

    The GET path shares this, so the dashboard's own queue was short by the same
    jobs it was hiding from the guard.
    """
    issues = get_all("/issues", {"state": "open", "labels": LABEL, "direction": "asc"})
    return [job for issue in issues if (job := _issue_to_job(issue))]


def list_open_prs() -> list[dict]:
    """Every open PR in the job repo, reduced to what matching a job needs
    (``job_status.Queue.pr_for``). Raises requests.RequestException upstream."""
    return [
        {
            "url": pr.get("html_url", ""),
            "title": pr.get("title") or "",
            "body": pr.get("body") or "",
            "branch": (pr.get("head") or {}).get("ref", ""),
        }
        for pr in get_all("/pulls", {"state": "open"})
    ]


def get_all(path: str, params: dict) -> list[dict]:
    """Every item of a paginated GET under the job repo, e.g. ``/issues``.
    Raises requests.RequestException upstream."""
    items: list[dict] = []
    for page in range(1, _MAX_PAGES + 1):
        r = requests.get(
            f"{GITHUB_API}/repos/{settings.GITHUB_TRANSLATION_REPO}{path}",
            headers=github_headers(),
            params={**params, "per_page": _PAGE_SIZE, "page": page},
            timeout=15,
        )
        r.raise_for_status()
        batch = r.json()
        items.extend(batch)
        # A short page is the last page — no Link-header parsing needed.
        if len(batch) < _PAGE_SIZE:
            break
    return items


def translation_blocked(job_type: str, slug: str) -> bool:
    """Whether no translation may be made of ``(job_type, slug)``: a book under
    copyright, whose translation would be a derivative of the protected English
    edition, or one retired as a duplicate (``corrections.RETIRED_BOOKS``),
    whose translation nobody could reach. The one owner of that rule: this
    filer refuses such a job, the coverage matrix locks its cells, and the
    demand list shows the work without a queue button."""
    return job_type == "book" and (slug in COPYRIGHT_BLOCKED_SLUGS or slug in RETIRED_BOOKS)


def queue_response(request, read_queue, capability) -> Response:
    """A job queue's GET: the cached GitHub read (``admin_cache.read_through``),
    trimmed to the languages the viewer may see; a 502 only when GitHub fails
    with nothing cached to fall back on."""
    try:
        read = read_queue()
    except requests.RequestException:
        return Response(
            {"detail": "GitHub is unreachable — try again shortly."},
            status=status.HTTP_502_BAD_GATEWAY,
        )
    jobs = read.value
    # Least privilege: a language-scoped user sees only their languages' jobs.
    allowed = allowed_languages(request, capability, AdminVerb.VIEW)
    if allowed is not None:
        jobs = [j for j in jobs if j["language"] in allowed]
    return Response(
        {
            "configured": True,
            "jobs": jobs,
            "read_at": read.read_at.isoformat(),
            # True: GitHub failed and this is the last queue it gave us.
            "stale": read.stale,
        }
    )


@requires(AdminCapability.TRANSLATE, verbs={"GET": AdminVerb.VIEW, "POST": AdminVerb.SUGGEST}, language_arg="language")
class AdminTranslationJobsView(AdminAudited, APIView):
    """GET the open translation queue; POST to enqueue one item."""

    audit_action = AdminAction.Action.TRANSLATION_JOB

    def audit_entry(self, request, response):
        # `created` distinguishes filing a job from pressing the button again on
        # one already open — both answer 2xx, and only the first spends anything.
        data = request.data
        target = ":".join(
            str(data.get(k, "")).strip().lower() for k in ("type", "slug", "language")
        )
        return target, {
            "created": response.data.get("created", False),
            "issue": (response.data.get("job") or {}).get("url", ""),
        }

    def get(self, request):
        if not settings.GITHUB_TRANSLATION_TOKEN:
            return Response({"configured": False, "jobs": []})
        # Through the admin cache, shared with the Activity log and the book
        # page: the dashboard, coverage matrix and language pages all ask, and a
        # paginated GitHub read is the slowest thing any of them wait on. The
        # duplicate-press guard in ``post`` still reads GitHub fresh.
        # ``?refresh=1`` (the dashboard's Refresh) skips the cached read.
        if request.query_params.get("refresh") in ("1", "true", "yes"):
            forget_queue()
        return queue_response(request, cached_translation_jobs, AdminCapability.TRANSLATE)

    def post(self, request):
        # Filing a translation job is a high-privilege lever: it spins up a
        # worker session and shapes the pipeline. It takes translate:approve
        # (super admins and Content admins). Language admins review and approve
        # translations but do NOT queue them — a founder product decision
        # (2026-09-21). GET stays open to a TRANSLATE/view grant, so language
        # admins still SEE queued state; only the enqueue is reserved.
        if not may_queue_translations(request):
            return Response(
                {"detail": "Only a super admin or content admin can queue translation work."},
                status=status.HTTP_403_FORBIDDEN,
            )
        type_ = str(request.data.get("type", "")).strip().lower()
        slug = str(request.data.get("slug", "")).strip().lower()
        language = str(request.data.get("language", "")).strip().lower()

        if type_ not in JOB_TYPES:
            return Response(
                {"detail": f"type must be one of {', '.join(JOB_TYPES)}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        # Validated against the registry, so a language the site doesn't know
        # can't be queued — and adding one is a row, not a code change.
        if language == "en" or language not in known_codes():
            return Response(
                {"detail": "language must be a known non-English code."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not re.fullmatch(r"[a-z0-9-]+", slug or ""):
            return Response({"detail": "invalid slug."}, status=status.HTTP_400_BAD_REQUEST)
        options, error = batch_options(request.data)
        if error:
            return Response({"detail": error}, status=status.HTTP_400_BAD_REQUEST)

        if translation_blocked(type_, slug):
            if slug in RETIRED_BOOKS:
                return Response(
                    {"detail": f"this book is retired in favour of {RETIRED_BOOKS[slug][0]};"
                     " translate that instead."},
                    status=status.HTTP_409_CONFLICT,
                )
            # A translation of a protected English edition is a derivative of it;
            # three shipped this way before this check existed (2026-09-24).
            return Response(
                {"detail": "this book is under copyright and can't be translated."},
                status=status.HTTP_451_UNAVAILABLE_FOR_LEGAL_REASONS,
            )

        resolved = _resolve_source(type_, slug, language)
        if resolved is None:
            return Response(
                {"detail": f"no English {type_} with slug {slug!r}."},
                status=status.HTTP_404_NOT_FOUND,
            )
        source_title, byline, exists = resolved
        if exists:
            return Response(
                {"detail": f"a {language} version of this {type_} already exists."},
                status=status.HTTP_409_CONFLICT,
            )
        if not settings.GITHUB_TRANSLATION_TOKEN:
            return Response(
                {
                    "detail": "Translation queue isn't configured — set "
                    "GITHUB_TRANSLATION_TOKEN in the API environment."
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        title = job_title(type_, slug, language)
        lang_name = language_entry(language)["name"]
        try:
            # Duplicate-press guard: one open issue per (type, slug, language).
            for job in _list_open_jobs():
                if (job["type"], job["slug"], job["language"]) == (type_, slug, language):
                    return Response({"job": job, "created": False})

            what = f"**{source_title}**" + (f" by {byline}" if byline else "")
            spec = {"type": type_, "slug": slug, "language": language}
            if options["batch"]:
                spec["batch"] = options["batch"]
                if options["per_pr"]:
                    spec["per_pr"] = options["per_pr"]
            extra = ""
            if options["priority"] == "urgent":
                extra += "**Urgent:** take this before older jobs.\n\n"
            if options["batch"]:
                extra += (
                    f"**Batch `{options['batch']}`:** ship the jobs of this batch together"
                    + (f", {options['per_pr']} per PR" if options["per_pr"] else "")
                    + ".\n\n"
                )
            if options["note"]:
                extra += f"**Note from the admin:** {options['note']}\n\n"
            body = (
                f"Translate the {type_} {what} into **{lang_name}** (`{language}`).\n\n"
                "```json\n"
                f"{json.dumps(spec)}\n"
                "```\n\n"
                f"{extra}"
                "Filed from the Ochorus admin dashboard. Processed one at a time by a "
                "Claude Code worker session — start one and say “process the translation "
                "queue” (see `.claude/skills/translation-worker`).\n\n"
                f"{_JOB_GUIDANCE[type_]}"
            )
            issue = file_issue(
                title, body, (URGENT_LABEL,) if options["priority"] == "urgent" else ()
            )
        except requests.RequestException:
            return Response(
                {"detail": "couldn't reach GitHub to file the job — try again shortly."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        job = _issue_to_job(issue)
        # The Activity page caches the open queue; let it see this one at once.
        forget_queue()
        return Response({"job": job, "created": True}, status=status.HTTP_201_CREATED)


#: The labels whose issues the Jobs board may act on: this queue's and the
#: content-edit queue's (``content_jobs.LABEL``). Anything else in the repo is
#: not a job, and the action refuses it.
_JOB_LABELS = frozenset({LABEL, "content-edit"})


@requires(AdminCapability.TRANSLATE, verb=AdminVerb.APPROVE)
class AdminJobActionView(AdminAudited, APIView):
    """POST ``{"number": N, "action": "release" | "withdraw"}`` on one open job issue.

    * ``release`` — drop a worker's ``in-progress`` claim, so the next run takes
      it (the translation-worker's crashed-run rule, done from the admin).
    * ``withdraw`` — close a job nobody should do, as *not planned*.

    Both leave a comment saying who did it from the admin. The issue is read
    first and must be an OPEN job issue (one of ``_JOB_LABELS``), so this can't
    close an arbitrary issue or PR in the repo.
    """

    audit_action = AdminAction.Action.TRANSLATION_JOB

    def audit_entry(self, request, response):
        return str(request.data.get("number", "")), {
            "op": str(request.data.get("action", "")),
            "ok": response.status_code < 400,
        }

    def post(self, request):
        action = str(request.data.get("action", "")).strip().lower()
        if action not in ("release", "withdraw"):
            return Response(
                {"detail": "action must be 'release' or 'withdraw'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            number = int(request.data.get("number"))
        except (TypeError, ValueError):
            return Response({"detail": "number must be an issue number."}, status=400)
        if not settings.GITHUB_TRANSLATION_TOKEN:
            return Response(
                {"detail": "The job queue isn't configured here."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        base = f"{GITHUB_API}/repos/{settings.GITHUB_TRANSLATION_REPO}/issues/{number}"
        who = getattr(request.user, "email", "") or "an admin"
        try:
            r = requests.get(base, headers=github_headers(), timeout=15)
            if r.status_code == 404:
                return Response({"detail": "no such issue."}, status=404)
            r.raise_for_status()
            issue = r.json()
            labels = {lbl.get("name", "") for lbl in issue.get("labels", [])}
            if "pull_request" in issue or not labels & _JOB_LABELS:
                return Response({"detail": "that issue isn't a job."}, status=400)
            if issue.get("state") != "open":
                return Response({"detail": "that job is already closed."}, status=409)
            if action == "release":
                if IN_PROGRESS_LABEL not in labels:
                    return Response({"detail": "nobody has claimed that job."}, status=409)
                requests.delete(
                    f"{base}/labels/{IN_PROGRESS_LABEL}", headers=github_headers(), timeout=15
                ).raise_for_status()
                comment = (
                    f"Claim released from the Ochorus admin by {who}: the next worker "
                    "run may take this job."
                )
            else:
                comment = f"Withdrawn from the Ochorus admin by {who}: not planned."
            requests.post(
                f"{base}/comments", headers=github_headers(), json={"body": comment}, timeout=15
            ).raise_for_status()
            if action == "withdraw":
                requests.patch(
                    base,
                    headers=github_headers(),
                    json={"state": "closed", "state_reason": "not_planned"},
                    timeout=15,
                ).raise_for_status()
        except requests.RequestException:
            return Response(
                {"detail": "couldn't reach GitHub — try again shortly."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        forget_queue()
        from .content_jobs import QUEUE_KEY  # content_jobs imports this module

        forget(QUEUE_KEY)
        return Response({"number": number, "action": action, "ok": True})
