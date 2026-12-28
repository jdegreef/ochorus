"""Rescan every chapter's citations on deploy.

"1John iii. 16" and "1 Jn 3:16" were stored as the Gospel's John 3:16, or not
at all. Clearing the stamps makes the same deploy's index_citations step read
the library again. Batched like 0233, so no one UPDATE holds the table.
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
        ("library", "0236_kuhlman_ravenhill_biography_authors"),
    ]

    operations = [migrations.RunPython(clear_stamps, migrations.RunPython.noop)]
