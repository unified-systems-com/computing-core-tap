"""Program — a running instance: the processes one execution of an executable started, keyed by what runs it."""

import re
from typing import Any, ClassVar

from django.core.exceptions import ValidationError
from django.db import models

from tap_plugin.computing_core.references import reference_problem

from tap_grid.event_time import NO_EVENT_TIME
from tap_grid.models import BaseModel

#: What ``entry`` may hold (req-computing-core-program-identity-4): one path of path characters only, not starting
#: with ``-`` (``/app/manage.py``, ``bin/run-x.sh``), or the module form ``-m <dotted.module.name>``. Nothing else:
#: ``=``, ``:``, ``@``, ``?``, ``&``, ``%``, a space or a scheme marks an argument or a URL, which can carry a secret.
ENTRY_PATH = re.compile(r"(?!-)[A-Za-z0-9_.~/+-]+")
ENTRY_MODULE = re.compile(r"-m [^\W\d]\w*(?:\.[^\W\d]\w*)*")

#: The key fields, fixed once written (req-computing-core-program-identity-5).
KEY_FIELDS: tuple[str, ...] = ("runs_on", "program_name", "path", "entry")


class Program(BaseModel):
    """A running instance: the bundle of processes triggered by the execution of an executable on a host.

    The gunicorn instance on the web container is one program; its workers are processes (not modelled yet). Two
    instances of gunicorn in two containers are two programs.

    Identity is ``(runs_on, program_name, path, entry)``:

    - ``runs_on`` is the canonical reference of the node that runs this instance, the source of its
      ``RUNS_PROGRAM`` edge: a container of any type, a host, an operating system, or another program (gunicorn
      runs tap-web). A column, not a dimension, because the runner can be any type. Built by
      ``computing_core.references.runner_ref``; a runner whose type declares no natural key is refused, never
      keyed by an entity id.
    - ``program_name`` is the name of what is really running (``gunicorn`` for ``python -m gunicorn``).
    - ``path`` is the executable executed, the interpreter binary when an interpreter runs the program.
    - ``entry`` is what the interpreter runs (``/app/manage.py``, ``-m gunicorn``), ``""`` when the executable is
      the program. Never the command line: arguments carry secrets, so no field holds them.

    ``version`` is a property: an instance upgraded in place is the same instance. The four key fields are fixed
    once written.

    Spec: specs/spec-computing-core-v0.md (req-computing-core-program-identity).
    """

    ENTITY_TYPE: ClassVar[str] = "computing_core__program"
    ENTITY_NAME: ClassVar[str] = "Program"
    ENTITY_DESCRIPTION: ClassVar[str] = (
        "A running instance: the bundle of processes one execution of an executable on a host started. Keyed by the "
        "node that runs it (runs_on, a container, host or another program), its name, the executable's path and, "
        "for an interpreter, the script or module it runs (entry). Two gunicorns in two containers are two programs. "
        "No command line is stored."
    )
    ENTITY_ICON: ClassVar[str] = "program"
    DEFAULT_DIMENSIONS: ClassVar[dict[str, str]] = {"tap.computing": "runtime"}
    NATURAL_KEY: ClassVar[tuple[str, ...]] = KEY_FIELDS
    # No event time: a program carries no time field.
    EVENT_TIME: ClassVar[Any] = NO_EVENT_TIME
    DEFAULT_DISPLAY: ClassVar[dict[str, Any]] = {
        "tap_viz": {
            "shape": "rectangle",
            "colors": {"fill": "#5EB289", "border": "#2B8359", "label": "#FFFFFF"},
        }
    }

    FIELD_CRUD_SCHEMA: ClassVar[dict[str, Any]] = {
        "runs_on": {"type": "string", "minLength": 1},
        "name": {"type": "string"},
        "program_name": {"type": "string", "minLength": 1},
        "version": {"type": "string"},
        "path": {"type": "string"},
        "entry": {"type": "string"},
    }

    FIELD_VALIDATION_SCHEMA: ClassVar[dict[str, Any]] = {
        "runs_on": {"validation": "function"},
        "name": {"validation": "jsonschema", "schema": {"type": "string"}},
        "program_name": {"validation": "jsonschema", "schema": {"type": "string", "minLength": 1}},
        "version": {"validation": "jsonschema", "schema": {"type": "string"}},
        "path": {"validation": "jsonschema", "schema": {"type": "string"}},
        "entry": {"validation": "function"},
    }
    CREATE_REQUIRED: ClassVar[list[str]] = ["runs_on", "program_name"]

    runs_on = models.TextField(
        blank=True,
        default="",
        help_text="The canonical reference of the node that runs this instance (its RUNS_PROGRAM source). Identity.",
    )
    name = models.CharField(max_length=255, blank=True, default="")
    program_name = models.CharField(
        max_length=255, blank=True, default="", db_index=True, help_text="The name of what is really running. Identity."
    )
    version = models.CharField(max_length=64, blank=True, default="", help_text="The version observed. Not identity.")
    path = models.CharField(
        max_length=1024,
        blank=True,
        default="",
        help_text="The executable executed; the interpreter for an interpreted program. Empty = not observed. Identity.",
    )
    entry = models.TextField(
        blank=True,
        default="",
        help_text="What the interpreter runs (a script path, -m <module>); empty when the executable is the program. "
        "Never the arguments. Identity.",
    )

    class Meta(BaseModel.Meta):
        db_table = "computing_core__program"

    def validate_runs_on(self) -> None:
        """``runs_on`` is the canonical reference of a node whose type declares a natural key (-identity-2, -3)."""
        problem = reference_problem(self.runs_on)
        if problem is not None:
            raise ValidationError({"runs_on": [problem]})

    def validate_entry(self) -> None:
        """``entry`` is ``""``, one path, or ``-m <module>``; never arguments (req-computing-core-program-identity-4)."""
        value = self.entry
        if not isinstance(value, str):
            raise ValidationError({"entry": ["entry must be a string."]})
        if value == "" or ENTRY_PATH.fullmatch(value) or ENTRY_MODULE.fullmatch(value):
            return
        raise ValidationError(
            {
                "entry": [
                    "entry is what an interpreter runs: one script path of the characters A-Z a-z 0-9 _ . ~ / + - (/app/manage.py) or "
                    "'-m <dotted.module>' (-m gunicorn), or empty when the executable is the program. It never holds "
                    "arguments or flags, which can carry secrets; store only the script or module."
                ]
            }
        )

    def validate(self) -> None:
        """The key fields do not change once the program exists (req-computing-core-program-identity-5)."""
        super().validate()
        if self.pk is None:
            return
        stored = type(self).objects.filter(pk=self.pk).values(*KEY_FIELDS).first()
        if stored is None:
            return
        changed = [f for f in KEY_FIELDS if stored[f] != getattr(self, f)]
        if changed:
            raise ValidationError(
                {
                    f: [
                        f"a program's {f} is fixed once written ({stored[f]!r}); a program with a new runner, name, "
                        "path or entry is a new instance. Create it, and let the old one retire."
                    ]
                    for f in changed
                }
            )

    def get_name(self) -> str:
        return self.name or self.program_name

    def __str__(self) -> str:
        return self.get_name()
