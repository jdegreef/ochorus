"""Admin dashboard API — content quality (the audit heuristics)."""

from __future__ import annotations

from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import AdminCapability, AdminVerb
from accounts.permissions import requires

from ..audit import AdminAudited
from ..content_audit import (
    DISMISSIBLE_CHECKS,
    chapter_lengths,
    dismissed_fingerprints,
    present,
    record_scan,
    scan_library,
    schedule_status,
    worst_books,
)
from ..invalidation import revision_cached
from ..models import AdminAction, AuditDismissal, AuditScan


@requires(AdminCapability.AUDIT, verb=AdminVerb.VIEW)
class AdminAuditView(APIView):
    """Content-quality and data-integrity audit for the admin dashboard.

    Quality checks port the ``book-qa`` skill's heuristics (generic titles,
    tiny/giant/fragmented chapters, missing drop caps, mid-sentence splits,
    text outside paragraphs, duplicate titles). Integrity checks cover structural problems (empty books,
    empty chapters, chapter-order gaps, broken reading-plan day references).

    Read-only, admin-gated. One streamed pass over chapters plus a few small
    aggregate/lookup queries; heuristics are advisory — read the body before
    acting (see the skill's known-accepted list).
    """


    #: The scan is a full pass over every chapter, so it is memoised on the
    #: content revision (in the key, like the public ETag): it recomputes only
    #: when content actually changes, not on every visit, language switch, or
    #: accept/undo. The TTL is a safety net for a change that bypasses the
    #: revision — a direct SQL-editor edit or a management command — without a
    #: worker restart; Re-run forces a fresh scan.
    #:
    #: It lives in the admin's on-disk cache (``library.admin_cache``), so it
    #: survives the worker's recycle every ~500 requests: before, a recycle
    #: dropped it from memory and the next visit paid for a full scan.
    SCAN_CACHE_SECONDS = 600

    def get(self, request):
        refresh = request.query_params.get("refresh") in ("1", "true", "yes")
        scan = self._cached_scan(refresh=refresh)
        language = (request.query_params.get("language") or "").strip()
        # Dismissals and the language filter are applied per request, NOT cached:
        # accepting a finding must take effect at once, without waiting for the
        # scan to expire, and it does not change the content.
        dismissed = dismissed_fingerprints()
        quality, integrity = present(scan, dismissed, language)
        return Response(
            {
                "quality": quality,
                "integrity": integrity,
                "languages": scan["languages"],
                "language_names": scan["language_names"],
                "language": language,
                "scanned_at": scan["scanned_at"],
                # What the scan behind this result covered, and why it ran:
                # "manual" (Re-run, recorded) or "view" (a cache miss on open).
                "scan": {**scan["scope"], "trigger": scan["trigger"]},
                # The nightly, recorded scan — distinct from the cached one above.
                "schedule": schedule_status(),
                "chapter_lengths": chapter_lengths(scan["lengths"], language),
                # Editions ranked by open quality flags, grouped server-side over
                # the uncapped scan (the item lists above stop at AUDIT_LIMIT).
                "worst_books": worst_books(scan, dismissed, language),
            }
        )

    def _cached_scan(self, *, refresh: bool) -> dict:
        """The full library scan, memoised under the content revision. Re-run
        (``refresh``) recomputes, overwrites the cached entry, and records an
        ``AuditScan`` (trigger "manual") so the run joins the scan history.

        A manual scan never emails: whoever pressed Re-run is looking at the
        result, and it is not an alert baseline either (see
        ``content_audit.alert_baseline``), so it can't swallow the nightly
        alert for a defect it happened to see first."""

        def scan() -> dict:
            if not refresh:
                return {**scan_library(), "trigger": "view"}
            fresh = {**scan_library(), "trigger": AuditScan.Trigger.MANUAL.value}
            record_scan(fresh, AuditScan.Trigger.MANUAL)
            return fresh

        return revision_cached(
            "admin", "audit:scan", scan, timeout=self.SCAN_CACHE_SECONDS, refresh=refresh
        )


@requires(AdminCapability.AUDIT, verbs={"POST": AdminVerb.ACT, "DELETE": AdminVerb.ACT}, language_arg="language")
class AdminAuditDismissView(AdminAudited, APIView):
    """Accept — or un-accept — one advisory quality finding.

    The audit's quality checks are heuristics with false positives, so a page
    that re-lists the same accepted findings on every run trains its reader to
    ignore it. POST records that a human looked and this one is fine (it drops
    out of the audit and is counted under the check's ``dismissed`` tally);
    DELETE puts it back. See :class:`~library.models.AuditDismissal`.

    Integrity findings are structural defects and are NOT dismissible — the
    check must be one of ``DISMISSIBLE_CHECKS`` or the write is refused, so a
    real broken plan day or missing chapter can never be quietly accepted away.
    """


    def audit_action_for(self, request):
        return (
            AdminAction.Action.AUDIT_RESTORE
            if request.method == "DELETE"
            else AdminAction.Action.AUDIT_DISMISS
        )

    @staticmethod
    def _src(request):
        """Where the target sits: the body on POST, the query string on DELETE
        (matching the client's undo)."""
        return request.query_params if request.method == "DELETE" else request.data

    @staticmethod
    def _parse(src) -> tuple[str, str, str, str]:
        """The four identity fields as trimmed strings. A chapter order arrives
        as a number and a duplicate title as text; both become the one `ref`."""
        ref = src.get("ref")
        return (
            (src.get("check") or "").strip(),
            (src.get("book") or "").strip(),
            (src.get("language") or "").strip(),
            "" if ref is None else str(ref).strip(),
        )

    def _fingerprint(self, src) -> tuple[str, str, str, str] | None:
        check, book, language, ref = self._parse(src)
        if check not in DISMISSIBLE_CHECKS or not (book and language and ref):
            return None
        return check, book, language, ref

    def audit_entry(self, request, response):
        check, book, language, ref = self._parse(self._src(request))
        return f"{check}:{book}:{language}", {"ref": ref}

    @staticmethod
    def _ok(check, book, language, ref, **extra):
        return {
            "ok": True, "check": check, "book": book,
            "language": language, "ref": ref, **extra,
        }

    def post(self, request):
        fp = self._fingerprint(request.data)
        if fp is None:
            return Response(
                {
                    "detail": "check (a quality check), book, language and ref are "
                    "required; integrity findings are fixed, not dismissed."
                },
                status=400,
            )
        check, book, language, ref = fp
        note = (request.data.get("note") or "").strip()
        _, created = AuditDismissal.objects.update_or_create(
            check_key=check,
            book=book,
            language=language,
            ref=ref,
            defaults={"note": note, "reviewer": getattr(request.user, "email", "") or ""},
        )
        return Response(
            self._ok(check, book, language, ref, created=created),
            status=201 if created else 200,
        )

    def delete(self, request):
        fp = self._fingerprint(request.query_params)
        if fp is None:
            return Response(
                {"detail": "check, book, language and ref are required."}, status=400
            )
        check, book, language, ref = fp
        deleted, _ = AuditDismissal.objects.filter(
            check_key=check, book=book, language=language, ref=ref
        ).delete()
        if not deleted:
            return Response({"detail": "No such dismissal to undo."}, status=404)
        return Response(self._ok(check, book, language, ref))
