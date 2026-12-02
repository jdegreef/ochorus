"""Index the Bible references cited in chapter bodies.

Scans each chapter's plain text for valid references (pythonbible-validated)
and stores them as ChapterCitation verse-id spans, which is what lets search
answer "John 3:16" with every passage that cites it.

Idempotent and incremental: only chapters whose `citations_indexed_at` is
unset are scanned (Chapter.save() clears the stamp when the body changes, and
fixture loads bypass save(), so fresh seeds arrive unstamped). Run on every
deploy via `manage.py release`; the steady state is zero rows. A full rescan
(after a parser fix clears every stamp, or `--all`) walks the whole corpus,
tens of thousands of chapters, so it reads them in small pk batches rather than
through one cursor held across the entire pass.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from library.models import Chapter, ChapterCitation
from library.scripture import extract_citations


class Command(BaseCommand):
    help = "Index Bible citations in chapter bodies (incremental; --all rescans)."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="Rescan every chapter.")

    def handle(self, *args, **opts):
        # body_html and the tsvector are never read here — the scan works off
        # body_text and stamps via .update(). Fetching them made an
        # every-deploy pass over the corpus several times heavier than the work
        # it was doing.
        qs = Chapter.objects.defer("body_html", "search_vector")
        if not opts["all"]:
            qs = qs.filter(citations_indexed_at__isnull=True)
        now = timezone.now()
        scanned = rows = 0
        for chapter in _in_batches(qs):
            cites = extract_citations(chapter.body_text)
            with transaction.atomic():
                chapter.citations.all().delete()
                if cites:
                    ChapterCitation.objects.bulk_create(
                        ChapterCitation(
                            chapter=chapter,
                            ref_text=c["ref"],
                            start_verse_id=c["start"],
                            end_verse_id=c["end"],
                            count=c["count"],
                        )
                        for c in cites
                    )
                # .update() skips save() so the stamp isn't immediately
                # re-cleared. Known, accepted race: a concurrent body save
                # between our read and this stamp loses its invalidation until
                # the next body save or --all; the window is sub-second and
                # deploy-time only.
                Chapter.objects.filter(pk=chapter.pk).update(citations_indexed_at=now)
            scanned += 1
            rows += len(cites)
        if scanned:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Indexed {rows} citations across {scanned} chapters."
                )
            )
        else:
            self.stdout.write("Citation index already current.")


BATCH = 200


def _in_batches(qs):
    """Yield ``qs``'s rows, fetching ``BATCH`` at a time by pk.

    A plain ``.iterator()`` outside a transaction is a WITH HOLD cursor, which
    Postgres materialises in one go: the body text of every chapter in the
    pass, read by a single statement. On a full rescan that statement is the
    one a server-side statement timeout would cancel. The pk list is cheap
    (the partial index answers it) and each batch is a short query.
    """
    pks = list(qs.order_by("pk").values_list("pk", flat=True))
    for i in range(0, len(pks), BATCH):
        yield from qs.filter(pk__in=pks[i : i + BATCH]).order_by("pk")
