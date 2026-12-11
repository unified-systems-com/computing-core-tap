"""Host Group — a named set of hosts that some authority keeps together."""

from typing import Any, ClassVar

from django.contrib.postgres.indexes import HashIndex
from django.db import models

from tap_plugin.computing_core.key_dimensions import HOST_GROUP_TYPE_ENTRY

from tap_grid.event_time import NO_EVENT_TIME
from tap_grid.models import BaseModel, Entity, clamp_to_fields
from tap_grid.natural_key import constituting_properties


class HostGroup(BaseModel):
    """A named set of hosts that some authority keeps together, such as a provider's scaling group.

    A host joins a group by ``<host> MEMBER_OF_HOST_GROUP <host_group>``. That edge is a reference,
    not containment: a host may be in several groups, and retiring a group ends only its
    memberships, never its hosts.

    Identity is ``(tap.computing.host_group_type, stable_id)``, the same mechanism ``host`` uses: the
    group type, an open dimension naming whose numbering the identifier comes from, and that
    identifier. The group type is stamped on the envelope's dimensions, never the payload, and is
    fixed once written. Not the display name, which two groups can share.

    computing_core names no group type and checks no ``stable_id`` shape: it stays vendor-agnostic, so
    the plugin that writes a group type names it, documents its ``stable_id`` in its own spec, and builds
    and checks that id itself (George 2026-12-10, Q25; req-computing-core-host-group-2).

    Ruled by George 2026-12-10 (stackarmor_vdr critical path): he chose option b of atc2's Q6
    ("computing_core gains a generic host group node with a membership edge; …", atc2's option text).

    Spec: specs/spec-computing-core-v0.md (req-computing-core-host-group).
    """

    ENTITY_TYPE: ClassVar[str] = "computing_core__host_group"
    ENTITY_NAME: ClassVar[str] = "Host Group"
    ENTITY_DESCRIPTION: ClassVar[str] = (
        "A named set of hosts that some authority keeps together, such as a provider's scaling "
        "group. Hosts join it by MEMBER_OF_HOST_GROUP, a reference: a host may be in several "
        "groups, and retiring a group ends only its memberships."
    )
    ENTITY_ICON: ClassVar[str] = "host-group"
    # No event time: what a group's event would be (its creation) is not held, and not every group type has one.
    EVENT_TIME: ClassVar[Any] = NO_EVENT_TIME
    DEFAULT_DIMENSIONS: ClassVar[dict[str, str]] = {"tap.computing": "host"}
    NATURAL_KEY: ClassVar[tuple[str, ...]] = (HOST_GROUP_TYPE_ENTRY, "stable_id")
    DEFAULT_DISPLAY: ClassVar[dict[str, Any]] = {
        "tap_viz": {
            "shape": "round-rectangle",
            "colors": {"fill": "#6F8AA3", "border": "#22394A", "label": "#FFFFFF"},
        }
    }

    # Endpoint rules for this plugin's own edges; a foreign edge type whose own endpoint list is
    # open or names this type is still admitted by the grid's permission union.
    INBOUND_EDGES: ClassVar[list[dict[str, Any]]] = [
        {"nodes": [{"type": "computing_core__host"}], "edges": [{"type": "MEMBER_OF_HOST_GROUP__computing_core"}]},
    ]

    FIELD_CRUD_SCHEMA: ClassVar[dict[str, Any]] = {
        "stable_id": {"type": "string", "minLength": 1},
        "name": {"type": "string"},
    }
    FIELD_VALIDATION_SCHEMA: ClassVar[dict[str, Any]] = {
        "stable_id": {"validation": "jsonschema", "schema": {"type": "string", "minLength": 1}},
        "name": {"validation": "jsonschema", "schema": {"type": "string"}},
    }
    CREATE_REQUIRED: ClassVar[list[str]] = ["stable_id"]

    # Unbounded, never truncated (no assumed vendor lengths): a group type's authority sets how long its
    # identifiers and names run, and computing_core assumes no length for any of them.
    stable_id = models.TextField(
        blank=True,
        default="",
        help_text="The group's identifier, numbered by the group type's own authority. Never the display name.",
    )
    name = models.TextField(
        blank=True, default="", help_text="Display name, as the group type's own authority gives it."
    )

    class Meta(BaseModel.Meta):
        db_table = "computing_core__host_group"
        # The natural-key search index, declared here under core's own name so core does not generate
        # its default btree (tap_grid.models._install_natural_key_index skips a declared one). A btree
        # entry is capped near 2704 bytes, which an unbounded stable_id can pass (a long identifier in
        # multi-byte characters); a hash index has no such cap and serves the equality lookup the key
        # search makes. Core indexes the spine's natural_key the same way.
        indexes = [HashIndex(fields=["stable_id"], name="nk_computing_core__host_group")]

    def host_group_type(self) -> str | None:
        """This group's ``tap.computing.host_group_type``, from the dimensions it is (or is being) written with."""
        value = constituting_properties([HOST_GROUP_TYPE_ENTRY], {}, self.key_dimensions())[HOST_GROUP_TYPE_ENTRY]
        return value if isinstance(value, str) else None

    def get_name(self) -> str:
        """The display label: ``name``, else ``stable_id``, clamped to the spine's ``Entity.name`` column.

        Only this projection is clamped, through core's ``clamp_to_fields`` (``req-grid-node-display``):
        the typed ``name`` and ``stable_id`` keep the whole value, and identity reads ``stable_id``.
        """
        return clamp_to_fields(self.name or self.stable_id, (Entity, "name"))

    def __str__(self) -> str:
        return self.name or self.stable_id
