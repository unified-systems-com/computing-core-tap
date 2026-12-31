"""Package stream — one package name as a distribution release ships it, across its versions."""

from typing import Any, ClassVar

from django.contrib.postgres.indexes import HashIndex
from django.db import models
from tap_plugin.computing_core.models.package import PURL_TYPE_PATTERN

from tap_grid.event_time import NO_EVENT_TIME
from tap_grid.models import BaseModel, Entity, clamp_to_fields


class PackageStream(BaseModel):
    """A binary package name as one distribution release ships it from one repository, every version.

    A distribution vendor's statement about a vulnerability is often made about a stream, not a
    release: "this package on this distribution release is not affected", "fixed in this package
    on that release". The statement has no version, because it covers every version the stream
    has shipped or will ship, so a ``package`` (one release, keyed with its version) cannot be its
    subject. The stream is the node such a statement points at, and the join from a host's
    installed ``package`` to its stream is the reader's (a VDR plugin's), made from the package's
    name and the host's distribution release.

    It is not a ``source_package``. A source package is what is built, at one version; a stream is
    what is shipped under one binary name, at every version. The same distribution can ship two
    streams of the same software under different repositories, which is why the repository is
    part of the key.

    Keyed ``(ecosystem, distro, repository, name)``, every part required and none defaulted: the
    writer states the repository by the name its source gives, the distribution's main repository
    included. ``distro`` and ``repository`` are open and carry the source's own spelling; their
    conventions live with the writer, not here.

    Spec: specs/spec-computing-core-v0.md (req-computing-core-package-stream).
    """

    ENTITY_TYPE: ClassVar[str] = "computing_core__package_stream"
    ENTITY_NAME: ClassVar[str] = "Package Stream"
    ENTITY_DESCRIPTION: ClassVar[str] = (
        "One binary or source package name as a distribution release ships it from one repository, across "
        "every version. What a distribution vendor's per-package statement (fixed, not affected) is "
        "about; a host's installed package joins to it by name and distribution release."
    )
    ENTITY_ICON: ClassVar[str] = "package"
    DEFAULT_DIMENSIONS: ClassVar[dict[str, str]] = {"tap.computing": "runtime"}
    NATURAL_KEY: ClassVar[tuple[str, ...]] = ("ecosystem", "distro", "repository", "name")
    # No event time: a stream spans every version and carries no release time of its own.
    EVENT_TIME: ClassVar[Any] = NO_EVENT_TIME
    DEFAULT_DISPLAY: ClassVar[dict[str, Any]] = {
        "tap_viz": {
            "shape": "rectangle",
            "colors": {"fill": "#8FB5CF", "border": "#5A7A96", "label": "#FFFFFF"},
        }
    }

    FIELD_CRUD_SCHEMA: ClassVar[dict[str, Any]] = {
        "ecosystem": {"type": "string", "pattern": PURL_TYPE_PATTERN},
        "distro": {"type": "string", "minLength": 1},
        "repository": {"type": "string", "minLength": 1},
        "name": {"type": "string", "minLength": 1},
    }
    FIELD_VALIDATION_SCHEMA: ClassVar[dict[str, Any]] = {
        name: {"validation": "jsonschema", "schema": schema} for name, schema in FIELD_CRUD_SCHEMA.items()
    }
    CREATE_REQUIRED: ClassVar[list[str]] = ["ecosystem", "distro", "repository", "name"]

    ecosystem = models.CharField(
        max_length=32,
        blank=True,
        default="",
        db_index=True,
        help_text="The package-URL type of the manager that ships it: apk, deb, rpm, ...",
    )
    distro = models.TextField(
        blank=True,
        default="",
        help_text="The distribution release the stream ships on, in the source's own spelling.",
    )
    repository = models.TextField(
        blank=True,
        default="",
        help_text="The repository the stream ships from, by the name the source gives, the main one included.",
    )
    name = models.CharField(max_length=255, blank=True, default="", help_text="Binary package name, as for package.")

    class Meta(BaseModel.Meta):
        db_table = "computing_core__package_stream"
        # The natural-key search index, declared under core's own name so core does not generate its
        # default composite btree (tap_grid.models._install_natural_key_index skips a declared one).
        # distro and repository are unbounded text, and a btree entry is capped near 2704 bytes, so a
        # long value would fail in the database instead of storing. A hash index on the bounded name
        # serves the key search's equality lookup; the other three columns filter the few rows it finds.
        indexes = [HashIndex(fields=["name"], name="nk_computing_core__pac_15b309f")]

    def get_name(self) -> str:
        # A display label, never identity: clamped to the spine's name column, because distro and
        # repository are unbounded and the label is composed from them (req-computing-core-package-stream-6).
        return clamp_to_fields(f"{self.name} ({self.distro}, {self.repository})", (Entity, "name"))

    def __str__(self) -> str:
        return self.get_name()
