"""File — a filesystem object, identified by the node that holds its path and the path itself."""

from typing import Any, ClassVar

from django.core.exceptions import ValidationError
from django.db import models

from tap_grid.event_time import NO_EVENT_TIME
from tap_grid.models import BaseModel
from tap_plugin.computing_core.references import reference_problem


class File(BaseModel):
    """A filesystem object, keyed by the node that holds it and its path.

    Identity is ``(contained_in, file_path)``. ``contained_in`` is the canonical reference of the node the
    path is in (a host, a pod, a program, an image, any node whose type declares a natural key). The same
    ``/usr/bin/x`` in two containers is two files; a file with no known container is refused, not keyed
    empty (Q468). The ``CONTAINS_FILE`` edge from the container is navigation only, not identity.

    Breaking change (computing_core, a minor bump before 1.0): migration 0011 refuses a database that holds file rows.
    Nothing in the field migrates: TAP 0.10 is fresh-grid only (Q468).
    """

    ENTITY_TYPE: ClassVar[str] = "computing_core__file"
    ENTITY_NAME: ClassVar[str] = "File"
    ENTITY_DESCRIPTION: ClassVar[str] = (
        "A filesystem object, keyed by the node that holds its path and the path. Two files at the same path in two "
        "containers are two files. Linked to its container by CONTAINS_FILE."
    )
    ENTITY_ICON: ClassVar[str] = "file"
    DEFAULT_DIMENSIONS: ClassVar[dict[str, str]] = {"tap.computing": "storage"}
    NATURAL_KEY: ClassVar[tuple[str, ...]] = ("contained_in", "file_path")
    # No event time: the model holds no file timestamp (mtime, ctime).
    EVENT_TIME: ClassVar[Any] = NO_EVENT_TIME
    DEFAULT_DISPLAY: ClassVar[dict[str, Any]] = {
        "tap_viz": {
            "shape": "rectangle",
            "colors": {"fill": "#B2A05E", "border": "#837228", "label": "#FFFFFF"},
        }
    }

    FIELD_CRUD_SCHEMA: ClassVar[dict[str, Any]] = {
        "name": {"type": "string"},
        "file_path": {"type": "string"},
        "contained_in": {"type": "string"},
        "file_type": {"type": "string"},
        "version": {"type": "string"},
    }

    FIELD_VALIDATION_SCHEMA: ClassVar[dict[str, Any]] = {
        "name": {"validation": "jsonschema", "schema": {"type": "string"}},
        "file_path": {"validation": "jsonschema", "schema": {"type": "string"}},
        "contained_in": {"validation": "function"},
        "file_type": {"validation": "jsonschema", "schema": {"type": "string"}},
        "version": {"validation": "jsonschema", "schema": {"type": "string"}},
    }
    CREATE_REQUIRED: ClassVar[list[str]] = ["contained_in", "file_path"]

    name = models.CharField(max_length=255, blank=True, default="")
    contained_in = models.CharField(
        max_length=2048,
        blank=True,
        default="",
        help_text="The canonical reference of the node that holds this file's path. Required: a file with no known "
        "container is refused, not keyed empty. Identity.",
    )
    file_path = models.CharField(max_length=1024, blank=True, default="", db_index=True, help_text="The path. Identity.")
    file_type = models.CharField(max_length=64, blank=True, default="")
    version = models.CharField(max_length=64, blank=True, default="")

    class Meta(BaseModel.Meta):
        db_table = "computing_core__file"

    def validate_contained_in(self) -> None:
        """``contained_in`` is the canonical reference of a node whose type declares a natural key (Q468)."""
        if not self.contained_in:
            raise ValidationError(
                {
                    "contained_in": [
                        "contained_in is required: the reference of the node that holds this file's path. A file "
                        "with no known container is refused, not keyed empty (Q468)."
                    ]
                }
            )
        problem = reference_problem(self.contained_in)
        if problem is not None:
            raise ValidationError({"contained_in": [problem]})

    def get_name(self) -> str:
        return self.name or self.file_path

    def __str__(self) -> str:
        return self.get_name()
