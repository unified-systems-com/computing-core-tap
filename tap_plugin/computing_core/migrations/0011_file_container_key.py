"""File identity: a file is keyed by the node that holds its path and the path (computing-core-tap#172, Q468).

Breaking (computing_core minor bump, pre-1.0). A stored file has no container, and which node holds its path was never
recorded, so its key cannot be filled in. Like the program migration (0002), this refuses a database that holds file
rows, before any schema change, and says to reload. Pre-users, the grid is reloaded rather than migrated (ruled
2026-11-13); a migration writes no grid rows.
"""

from django.db import migrations, models


class StoredFilesPresent(RuntimeError):
    """The database holds file rows written before a file was keyed by its container; this migration will not run."""


def refuse_stored_files(apps, schema_editor):
    """Refuse to migrate a database that holds any file (Q468, #172).

    A file stored before this migration has no container, and its key cannot be filled in. So the migration stops
    before any schema change, changing nothing, and says what to do. An empty table (every fresh install) passes.
    """
    alias = schema_editor.connection.alias if schema_editor is not None else "default"
    file_model = apps.get_model("computing_core", "File")
    history_model = apps.get_model("computing_core", "HistoricalFile")
    # Both tables: history can outlive its live row, and a history row would otherwise take the empty default.
    count = file_model._base_manager.using(alias).count() + history_model._base_manager.using(alias).count()
    if count:
        raise StoredFilesPresent(
            f"computing_core 0011_file_container_key refuses to run: the database holds {count} "
            "computing_core__file row(s) written before a file was keyed by the node that holds its path, and their "
            "contained_in cannot be filled in. Nothing in the field migrates: TAP 0.10 is fresh-grid only (ruled "
            "2026-11-13, Q468 (ii)). Stand the database up fresh and re-import; do not migrate it."
        )


def refuse_rollback_over_files(apps, schema_editor):
    """Refuse to unapply this migration over any file: rolling back drops ``contained_in``, which is identity (#172)."""
    alias = schema_editor.connection.alias if schema_editor is not None else "default"
    file_model = apps.get_model("computing_core", "File")
    history_model = apps.get_model("computing_core", "HistoricalFile")
    count = file_model._base_manager.using(alias).count() + history_model._base_manager.using(alias).count()
    if count:
        raise StoredFilesPresent(
            f"computing_core 0011_file_container_key refuses to roll back: the database holds {count} "
            "computing_core__file row(s) keyed by contained_in and file_path, and rolling back would drop that identity. "
            "Reload the grid at the earlier version instead of rolling back (pre-users ruling, 2026-11-13)."
        )


CONTAINED_IN_HELP = (
    "The canonical reference of the node that holds this file's path. Required: a file with no known container is "
    "refused, not keyed empty. Identity."
)


class Migration(migrations.Migration):

    dependencies = [
        ("computing_core", "0010_history_subject_index"),
        ("tap_grid", "0001_baseline"),
    ]

    operations = [
        # First: refuse a database holding files before any schema change (Q468).
        migrations.RunPython(refuse_stored_files, migrations.RunPython.noop),
        migrations.AddField(
            model_name="file",
            name="contained_in",
            field=models.CharField(blank=True, default="", help_text=CONTAINED_IN_HELP, max_length=2048),
        ),
        migrations.AddField(
            model_name="historicalfile",
            name="contained_in",
            field=models.CharField(blank=True, default="", help_text=CONTAINED_IN_HELP, max_length=2048),
        ),
        migrations.AddIndex(
            model_name="file",
            index=models.Index(fields=["contained_in", "file_path"], name="nk_computing_core__file"),
        ),
        # Last, so it runs first on a rollback: refuse to drop the identity column over stored files.
        migrations.RunPython(migrations.RunPython.noop, refuse_rollback_over_files),
    ]
