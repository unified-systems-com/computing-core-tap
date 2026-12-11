"""Host Group — a named set of hosts that some authority keeps together."""

import re
from typing import Any, ClassVar

from django.contrib.postgres.indexes import HashIndex
from django.core.exceptions import ValidationError
from django.db import models

from tap_plugin.computing_core.key_dimensions import (
    AWS_ACCOUNT_ID_PATTERN,
    AWS_AUTOSCALING_GROUP,
    AWS_REGION_CODE_PATTERN,
    AWS_TAG,
    HOST_GROUP_TYPE_ENTRY,
)

from tap_grid.event_time import NO_EVENT_TIME
from tap_grid.models import BaseModel, Entity, clamp_to_fields
from tap_grid.natural_key import constituting_properties

#: The shape of ``stable_id`` for a host group type that fixes one (``req-computing-core-host-group-3``). A
#: type not listed here is not checked.
#: An AWS Auto Scaling group's id is ``<account>:<region>:<name>`` (``key_dimensions.aws_autoscaling_group_stable_id``):
#: the 12-digit account id, the region code (no ``:``), and the group's own name, which may hold any character AWS
#: allows, ``:`` included, so it is any non-empty text, matched across line breaks. The ARN form of v0.13.2 is retired
#: (George chose option b of atc2 Q20, 2026-12-10; aws-core-tap#347).
#: An AWS tag group's id is ``<encoded Key>=<Value>`` (``key_dimensions.aws_tag_group_stable_id``): the key is
#: non-empty and holds no literal ``=``, and a ``%`` in it only as ``%25`` or ``%3D``; the value is anything,
#: empty included, since AWS allows an empty tag value.
STABLE_ID_PATTERNS: dict[str, str] = {
    AWS_AUTOSCALING_GROUP: rf"(?s){AWS_ACCOUNT_ID_PATTERN}:{AWS_REGION_CODE_PATTERN}:.+",
    AWS_TAG: r"(?s)(?:[^=%]|%25|%3D)+=.*",
}


class HostGroup(BaseModel):
    """A named set of hosts that some authority keeps together, such as an AWS Auto Scaling group.

    A host joins a group by ``<host> MEMBER_OF_HOST_GROUP <host_group>``. That edge is a reference,
    not containment: a host may be in several groups, and retiring a group ends only its
    memberships, never its hosts.

    Identity is ``(tap.computing.host_group_type, stable_id)``, the same mechanism ``host`` uses: the
    group type, an open dimension naming whose numbering the identifier comes from, and that
    identifier. The group type is stamped on the envelope's dimensions, never the payload, and is
    fixed once written. Not the display name, which two groups can share.

    Two conventions are documented:

    - ``aws-autoscaling-group``: ``stable_id`` is ``<account>:<region>:<name>`` (the 12-digit account
      id, the region code, the group's own name), and ``name`` is the group's own name. AWS makes a
      group name unique within one account and region, so the group a collected Auto Scaling group
      names and the group an instance's ``aws:autoscaling:groupName`` tag names are one group.
      ``key_dimensions.aws_autoscaling_group_stable_id`` builds the id.
    - ``aws-tag``: a group one AWS tag declares, ONE group across every AWS account (the key never
      names an account). ``stable_id`` is ``<Key>=<Value>`` with ``%`` and ``=`` percent-encoded
      (``%25``, ``%3D``) in the key only, so the first literal ``=`` is the separator even when a key
      holds one: tag ``team=a`` / ``web`` is ``team%3Da=web``. ``name`` is ``<Key>=<Value>`` as
      written, unencoded (``team=a=web``). ``key_dimensions.aws_tag_group_stable_id`` builds the id.

    aws_core fills both, from one configurable action; computing_core only documents them. The
    dimension is open: other group types are documented in the spec as they are ruled.

    Ruled by George 2026-12-10 (stackarmor_vdr critical path, source RULING.md): he chose option b of
    atc2's Q6 ("computing_core gains a generic host group node with a membership edge; aws_core maps
    to it", atc2's option text); Q12, verbatim, "let's make it a configurable action in aws_core";
    Q15, verbatim, "Q15 recommendation 1, across accounts". The ``aws-autoscaling-group`` key: George
    chose option b of atc2 Q20 ("re-key ASG groups by ``<account>:<region>:<name>`` so the tag and a
    collected ASG are one group", atc2's option text), aws-core-tap#347.

    Spec: specs/spec-computing-core-v0.md (req-computing-core-host-group).
    """

    ENTITY_TYPE: ClassVar[str] = "computing_core__host_group"
    ENTITY_NAME: ClassVar[str] = "Host Group"
    ENTITY_DESCRIPTION: ClassVar[str] = (
        "A named set of hosts that some authority keeps together, such as an AWS Auto Scaling "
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

    # Unbounded, never truncated (no assumed vendor lengths): AWS documents an Auto Scaling group name
    # of up to 255 characters (AutoScalingGroupName, XmlStringMaxLen255), and a tag key of up to 128
    # and a value of up to 256, so an encoded aws-tag id runs past 385 once a key's `=` or `%` is
    # encoded. A group type not yet documented gets no assumed length either.
    stable_id = models.TextField(
        blank=True,
        default="",
        help_text="The group's identifier, numbered by its group type (account:region:name for an Auto Scaling group; an encoded Key=Value for an AWS tag group). Never the display name.",
    )
    # Unbounded too: an aws-tag group's name is its Key=Value as written, up to 128 + 1 + 256 characters.
    name = models.TextField(
        blank=True, default="", help_text="Display name; an Auto Scaling group's own name, or an AWS tag group's Key=Value as written."
    )

    class Meta(BaseModel.Meta):
        db_table = "computing_core__host_group"
        # The natural-key search index, declared here under core's own name so core does not generate
        # its default btree (tap_grid.models._install_natural_key_index skips a declared one). A btree
        # entry is capped near 2704 bytes, which an unbounded stable_id can pass (a long group name or
        # tag in multi-byte characters); a hash index has no such cap and serves the
        # equality lookup the key search makes. Core indexes the spine's natural_key the same way.
        indexes = [HashIndex(fields=["stable_id"], name="nk_computing_core__host_group")]

    def host_group_type(self) -> str | None:
        """This group's ``tap.computing.host_group_type``, from the dimensions it is (or is being) written with."""
        value = constituting_properties([HOST_GROUP_TYPE_ENTRY], {}, self.key_dimensions())[HOST_GROUP_TYPE_ENTRY]
        return value if isinstance(value, str) else None

    def validate(self) -> None:
        """``stable_id`` has the shape its group type fixes, when the type fixes one (req-computing-core-host-group-3)."""
        group_type = self.host_group_type()
        pattern = STABLE_ID_PATTERNS.get(group_type or "")
        if pattern is not None and not re.fullmatch(pattern, self.stable_id):
            raise ValidationError({"stable_id": [f"stable_id for host group type {group_type!r} must match {pattern}."]})

    def get_name(self) -> str:
        """The display label: ``name``, else ``stable_id``, clamped to the spine's ``Entity.name`` column.

        Only this projection is clamped, through core's ``clamp_to_fields`` (``req-grid-node-display``):
        the typed ``name`` and ``stable_id`` keep the whole value, and identity reads ``stable_id``.
        """
        return clamp_to_fields(self.name or self.stable_id, (Entity, "name"))

    def __str__(self) -> str:
        return self.name or self.stable_id
