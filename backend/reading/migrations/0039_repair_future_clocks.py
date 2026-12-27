"""Bring stored stamps from wrong device clocks back to earth.

Until now a device whose clock was set far ahead could store a position, a
removal or a shelf edit "newer" than anything an honest device can write, and so
freeze it on every device. New writes are held to the server's clock
(``reading.views._client_dt``); this repairs the rows already stored. A stamp
within a day of the server's is left alone, as there.
"""

from datetime import UTC, datetime, timedelta

from django.db import migrations
from django.db.models import F

SKEW = timedelta(days=1)


def repair(apps, schema_editor):
    now = datetime.now(UTC)
    latest_ok = now + SKEW

    # The server's own stamp says when the write really arrived.
    Progress = apps.get_model("reading", "ReadingProgress")
    Progress.objects.filter(client_updated_at__gt=latest_ok).update(
        client_updated_at=F("updated_at")
    )
    # A removal has no server stamp; now is the latest it can have been made.
    apps.get_model("reading", "Removal").objects.filter(removed_at__gt=latest_ok).update(
        removed_at=now
    )

    now_ms = int(now.timestamp() * 1000)
    latest_ms = int(latest_ok.timestamp() * 1000)
    for shelf in apps.get_model("reading", "CustomShelf").objects.iterator():
        fields = {}
        if shelf.client_updated_at > latest_ok:
            fields["client_updated_at"] = shelf.updated_at
        if shelf.client_created_at > latest_ok:
            fields["client_created_at"] = shelf.updated_at
        books = shelf.books if isinstance(shelf.books, list) else []
        if any(isinstance(b, dict) and b.get("at", 0) > latest_ms for b in books):
            fields["books"] = [
                {**b, "at": now_ms} if isinstance(b, dict) and b.get("at", 0) > latest_ms else b
                for b in books
            ]
        if fields:
            # A queryset update: `updated_at` is auto_now and still the truth.
            type(shelf).objects.filter(pk=shelf.pk).update(**fields)


class Migration(migrations.Migration):
    dependencies = [("reading", "0038_readingprogress_reread")]

    operations = [migrations.RunPython(repair, migrations.RunPython.noop)]
