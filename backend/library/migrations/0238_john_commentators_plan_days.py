"""Move the plan "John with the Great Commentators" onto the book of that name.

The plan shipped reading A Catena on John. `seed_plans` reconciles an existing
plan's prose but never its days, so the live rows are moved here. Day N reads
John N (chapter order N + 1) in both books, so no reader loses their place.
``PlanDay.book_slug`` is a soft reference: the book itself is seeded later in
the same release.
"""

from django.db import migrations

PLAN = "john-with-the-great-commentators"
CATENA = "catena-on-john"


def repoint(apps, old, new):
    apps.get_model("library", "PlanDay").objects.filter(plan__slug=PLAN, book_slug=old).update(book_slug=new)


def forwards(apps, schema_editor):
    repoint(apps, CATENA, PLAN)


def backwards(apps, schema_editor):
    repoint(apps, PLAN, CATENA)


class Migration(migrations.Migration):
    dependencies = [("library", "0237_rescan_citations_for_tight_prefixes")]

    operations = [migrations.RunPython(forwards, backwards)]
