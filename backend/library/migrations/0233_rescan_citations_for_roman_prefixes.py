"""Rescan every chapter's Bible citations once.

The citation parser now reads "I. John iv. 17" as 1 John (it used to index the
Gospel of John) and "II. Cor. v. 17" at all. `index_citations` only scans
chapters whose stamp is unset, so clearing the stamp is what makes the next
release re-index the corpus with the corrected parser (a few seconds).
"""

from django.db import migrations


def clear_stamps(apps, schema_editor):
    apps.get_model("library", "Chapter").objects.update(citations_indexed_at=None)


class Migration(migrations.Migration):
    dependencies = [
        ("library", "0232_admin_action_deploy_chore"),
    ]

    operations = [migrations.RunPython(clear_stamps, migrations.RunPython.noop)]
