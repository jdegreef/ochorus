"""The "Content review" capability is gone with the translation review queue
(founder decision, 2026-12-07: AI translation is trusted, so there is no
"unreviewed" state to work through). Its grants go, and a Reviewer — a
contributor plus review:act — is a Contributor again."""

from django.db import migrations


def forwards(apps, schema_editor):
    AdminGrant = apps.get_model("accounts", "AdminGrant")
    AdminGrant.objects.filter(capability="review").delete()
    AdminGrant.objects.filter(role_label="reviewer").update(role_label="contributor")


class Migration(migrations.Migration):
    dependencies = [("accounts", "0015_prompttally")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
