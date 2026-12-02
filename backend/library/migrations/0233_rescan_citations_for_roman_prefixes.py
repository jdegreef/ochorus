"""Rescan every chapter's Bible citations once.

The citation parser now reads "I. John iv. 17" as 1 John (it used to index the
Gospel of John) and "II. Cor. v. 17" at all. `index_citations` only scans
chapters whose stamp is unset, so clearing the stamp is what makes the next
release re-index the corpus with the corrected parser.

Cleared in BATCHES, outside a transaction. The first version was one
`UPDATE library_chapter SET citations_indexed_at = NULL` over the whole corpus
(~50k rows), and production cancelled it with "canceling statement due to
statement timeout" — the deploy of e626752 failed in pre-deploy. The stamp is
covered by the partial index `idx_chapter_uncited`, so no row update is HOT:
every row gets a new tuple and a new entry in every index on the table,
including the chapter search-vector GIN. One statement doing that 50k times is
far slower than its row count suggests. Small statements each stay well under
the cap, and nothing here needs all-or-nothing: a rerun after a partial failure
just carries on, because only rows still stamped are touched.

This migration never completed against production (the failed attempt rolled
back whole), so rewriting it in place is safe.
"""

from django.db import migrations

BATCH = 500


def clear_stamps(apps, schema_editor):
    Chapter = apps.get_model("library", "Chapter")
    stamped = Chapter.objects.filter(citations_indexed_at__isnull=False)
    pks = list(stamped.order_by("pk").values_list("pk", flat=True))
    for i in range(0, len(pks), BATCH):
        Chapter.objects.filter(
            pk__in=pks[i : i + BATCH], citations_indexed_at__isnull=False
        ).update(citations_indexed_at=None)


class Migration(migrations.Migration):
    # Each batch commits on its own (see the docstring).
    atomic = False

    dependencies = [
        ("library", "0232_admin_action_deploy_chore"),
    ]

    operations = [migrations.RunPython(clear_stamps, migrations.RunPython.noop)]
