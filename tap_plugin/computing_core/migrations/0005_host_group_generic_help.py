# Written to match makemigrations' output for this change (checked with makemigrations --check).

from django.db import migrations, models


class Migration(migrations.Migration):
    """Only the host group's ``stable_id`` and ``name`` help text moves, to vendor-neutral wording that names
    no group type (George 2026-12-10, Q25), so a group type documented by another plugin never needs another
    migration here. No schema change, no data operation; depends only on 0004, so it adds no tap_grid floor
    (checked by hand)."""

    dependencies = [
        ('computing_core', '0004_host_group_stable_id_help'),
    ]

    operations = [
        migrations.AlterField(
            model_name='historicalhostgroup',
            name='name',
            field=models.TextField(blank=True, default='', help_text="Display name, as the group type's own authority gives it."),
        ),
        migrations.AlterField(
            model_name='historicalhostgroup',
            name='stable_id',
            field=models.TextField(blank=True, default='', help_text="The group's identifier, numbered by the group type's own authority. Never the display name."),
        ),
        migrations.AlterField(
            model_name='hostgroup',
            name='name',
            field=models.TextField(blank=True, default='', help_text="Display name, as the group type's own authority gives it."),
        ),
        migrations.AlterField(
            model_name='hostgroup',
            name='stable_id',
            field=models.TextField(blank=True, default='', help_text="The group's identifier, numbered by the group type's own authority. Never the display name."),
        ),
    ]
