"""Plan the writes for a tag's live pointer (``req-computing-core-registry-5``, ``-9``).

A registry read says what a tag resolves to at one moment. This module decides what the grid
should be written from that read, given the live ``RESOLVES_TO_IMAGE`` edge the grid holds now.
It does no I/O: the caller reads the live edge, sends the planned batches to GRIFT in order, and
reports back which one applied.

The rules, all of them from the spec:

- **First write** (no live edge): one batch creates the live edge. Nothing compares against it, so
  two first writers can each create one. That is the open one-live-edge question (Q328); it is not
  closed here.
- **Move** (a later ``observed_at``): one batch removes the old live edge with its version as the
  declared ``entity_expected_version``, and creates the new one. The version check runs under a row
  lock in the same transaction, and any conflict fails the whole batch, so nothing is half-applied.
  The writer does not retry. If the batch fails, the caller sends ``loss_batches`` instead.
- **Lost move** (the batch failed on a version conflict): ``loss_batches`` records the observation as
  a ``TAGS_IMAGE`` sighting with its ``detected_at``. The next collector run reads the registry
  again, so the live pointer may lag until then.
- **Older observation**: it is a sighting, never the live pointer. ``TAGS_IMAGE`` only.
- **Equal ``observed_at``, same digest**: nothing to write.
- **Equal ``observed_at``, different digest**: the live edge is kept, the conflict is recorded as a
  sighting, and the plan says so in ``conflict``, so the caller logs it. It is not dropped silently.

Batches are GRIFT dictionaries in the shape ``sbom/batch.py`` builds. Entities are named by
``entity_id``, which the caller mints (edge ids are UUIDv7 in the grid).
"""

from __future__ import annotations

import datetime as _dt
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

__all__ = [
    "LiveEdge",
    "Plan",
    "PlanKind",
    "plan_tag_pointer",
]

PlanKind = Literal["first", "move", "older", "unchanged", "conflict"]

#: The dimensions every runtime edge carries (``default_dimensions`` of the edge definitions).
RUNTIME_DIMENSIONS: dict[str, str] = {"tap.computing": "runtime"}


@dataclass(frozen=True)
class LiveEdge:
    """The live ``RESOLVES_TO_IMAGE`` edge of one tag, as the caller read it."""

    edge_id: str
    version: int
    target_entity_id: str
    observed_at: str  # RFC 3339 with a zone, as stored


@dataclass(frozen=True)
class Plan:
    """What to write for one registry observation.

    ``batches`` are sent in order; ``loss_batches`` replace ``batches`` only if the move batch
    fails on a version conflict. ``conflict`` names an equal-time, different-digest case the caller
    must log.
    """

    kind: PlanKind
    batches: tuple[dict[str, Any], ...] = ()
    loss_batches: tuple[dict[str, Any], ...] = ()
    conflict: str | None = None
    notes: list[str] = field(default_factory=list)


def _parse_observed(value: str, label: str) -> _dt.datetime:
    """An RFC 3339 date-time with a zone. A naive time is refused: it cannot be ordered."""
    try:
        parsed = _dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:  # pragma: no cover - message names the field
        raise ValueError(f"{label} is not an RFC 3339 date-time: {value!r}") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{label} needs a zone, got {value!r}")
    return parsed


def _edge_envelope(edge_id: str, edge_type: str, from_id: str, to_id: str, properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "entity": {"entity_id": edge_id, "entity_type": "edge", "dimensions": dict(RUNTIME_DIMENSIONS)},
        "edge": {
            "edge_type": edge_type,
            "from_entity_id": from_id,
            "to_entity_id": to_id,
            "properties": properties,
        },
    }


def _batch(
    batch_entity_id: str,
    name: str,
    *,
    edges: list[dict[str, Any]],
    deletes_edges: list[dict[str, Any]] | None = None,
    on_tombstoned: str = "ignore",
) -> dict[str, Any]:
    batch: dict[str, Any] = {
        "batch_entity": {"entity_id": batch_entity_id, "entity_type": "batch", "name": name, "dimensions": {}},
        "batch_node": {"name": name, "description": "", "source": "computing_core.container_registry", "metadata": {}},
        "nodes": [],
        "edges": edges,
    }
    if deletes_edges:
        batch["deletes"] = {
            "on_missing": "error",
            "on_tombstoned": on_tombstoned,
            "edges": deletes_edges,
            "nodes": [],
        }
    return batch


def plan_tag_pointer(
    *,
    tag_entity_id: str,
    host_entity_id: str,
    observed_at: str,
    live: LiveEdge | None,
    new_id: Callable[[], str],
    batch_id: Callable[[], str],
) -> Plan:
    """Plan the writes for one registry read of one tag.

    ``tag_entity_id`` and ``host_entity_id`` are the ids of the ``image_tag`` and the host the tag
    resolved to. ``observed_at`` is when the registry was asked. ``live`` is the live edge read from
    the grid, or ``None`` if the tag has none. ``new_id`` mints an edge id and ``batch_id`` a batch
    id; the caller supplies them, so the plan is deterministic under test.
    """
    observed = _parse_observed(observed_at, "observed_at")

    def sighting() -> dict[str, Any]:
        return _batch(
            batch_id(),
            "tag sighting",
            edges=[
                _edge_envelope(
                    new_id(),
                    "TAGS_IMAGE__computing_core",
                    tag_entity_id,
                    host_entity_id,
                    {"detected_at": observed_at},
                )
            ],
        )

    def live_pointer() -> dict[str, Any]:
        return _edge_envelope(
            new_id(),
            "RESOLVES_TO_IMAGE__computing_core",
            tag_entity_id,
            host_entity_id,
            {"observed_at": observed_at},
        )

    if live is None:
        return Plan(
            kind="first",
            batches=(_batch(batch_id(), "tag live pointer", edges=[live_pointer()]),),
            notes=["first write: no live edge to compare against (one-live-edge question open)"],
        )

    live_time = _parse_observed(live.observed_at, "live observed_at")

    if observed == live_time:
        if live.target_entity_id == host_entity_id:
            return Plan(kind="unchanged")
        return Plan(
            kind="conflict",
            batches=(sighting(),),
            conflict=(
                f"equal observed_at {observed_at} names digest {host_entity_id} but the live edge "
                f"holds {live.target_entity_id}; the live edge is kept and the sighting recorded"
            ),
        )

    if observed < live_time:
        return Plan(
            kind="older",
            batches=(sighting(),),
            notes=["older observation: recorded as a sighting, not the live pointer"],
        )

    # Strictly newer, same digest: the live edge is replaced in place (its plain identity is the
    # same edge), compared by its version. Nothing is deleted, so the identity cannot collide.
    if live.target_entity_id == host_entity_id:
        replace = _batch(
            batch_id(),
            "tag live pointer refresh",
            edges=[
                {
                    **_edge_envelope(
                        live.edge_id,
                        "RESOLVES_TO_IMAGE__computing_core",
                        tag_entity_id,
                        host_entity_id,
                        {"observed_at": observed_at},
                    ),
                    "entity": {
                        "entity_id": live.edge_id,
                        "entity_type": "edge",
                        "dimensions": dict(RUNTIME_DIMENSIONS),
                        "entity_expected_version": live.version,
                    },
                }
            ],
        )
        return Plan(kind="move", batches=(replace,), loss_batches=(sighting(),))

    # Strictly newer, different digest: the move is one batch, compared by the old edge's version.
    # on_tombstoned is "error", not "ignore": GRIFT returns a tombstoned delete target before it checks
    # entity_expected_version, so "ignore" would let a move whose old edge a competing writer already
    # retired still create its new live edge. "error" refuses the whole batch, and the caller takes the
    # loss path.
    move = _batch(
        batch_id(),
        "tag live pointer move",
        edges=[live_pointer()],
        on_tombstoned="error",
        deletes_edges=[
            {
                "entity_id": live.edge_id,
                "entity_type": "edge",
                "reason": "moved to a newer registry observation",
                "entity_expected_version": live.version,
            }
        ],
    )
    return Plan(kind="move", batches=(move,), loss_batches=(sighting(),))
