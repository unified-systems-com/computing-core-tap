"""Node references: a node named by its entity type and natural key, written canonically.

A reference is ``{"type": <entity_type>, "key": {<entry>: <value>, ...}}`` as JSON with sorted keys, compact
separators and non-ASCII kept. ``key`` maps each entry of the referenced type's ``NATURAL_KEY`` (a column, a JSON
path, or a ``dimension:<name>`` entry, by its entry name) to its value, the same map a GRIFT ``to_key`` carries. The
same node gives the same string on every grid, and nothing is named by an entity id.

This is the substrate's copy of the reference ``fedramp_20x_vdr`` writes on an exposure
(``tap_plugin.fedramp_20x_vdr.exposures.node_ref``, ``req-fedramp-20x-vdr-exposure-2``); the two give one string
for one node. A ``program``'s ``runs_on`` holds one (``req-computing-core-program-identity``).

Django-free at import: the registry is read only by :func:`runner_ref` and :func:`reference_problem`.

Spec: specs/spec-computing-core-v0.md (req-computing-core-program-identity).
"""

from __future__ import annotations

import datetime
import decimal
import json
import uuid
from collections.abc import Mapping
from typing import Any


class UnkeyableRunnerError(ValueError):
    """The node named cannot be referenced: its type is unregistered, declares no natural key, or is keyless."""


def _json_value(value: Any) -> Any:
    """A natural-key value as JSON: strings, numbers, booleans and JSON documents as they are; a UUID, date or decimal
    as its canonical text, so the reference is stable whatever Python type the column returns."""
    if value is None or isinstance(value, str | bool | int | float):
        return value
    if isinstance(value, uuid.UUID):
        return str(value).lower()
    if isinstance(value, datetime.datetime):
        aware = value if value.tzinfo is not None else value.replace(tzinfo=datetime.UTC)
        return aware.astimezone(datetime.UTC).isoformat()
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return format(value.normalize(), "f")
    if isinstance(value, Mapping):
        return {str(k): _json_value(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_json_value(v) for v in value]
    return str(value)


def node_ref(entity_type: str, natural_key: Mapping[str, Any]) -> str:
    """The canonical reference of a node, from its entity type and the map of its ``NATURAL_KEY`` entries to values.

    Formatting only: it does not check that the type can be keyed (see :func:`runner_ref`).
    """
    if not isinstance(entity_type, str) or not entity_type:
        raise ValueError("entity_type must be a non-empty string")
    return json.dumps(
        {"type": entity_type, "key": {str(k): _json_value(v) for k, v in natural_key.items()}},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def _declared_key(entity_type: str) -> tuple[Any, tuple[str, ...]]:
    """The registered model of ``entity_type`` and its tuple ``NATURAL_KEY``; :class:`UnkeyableRunnerError` if none."""
    from tap_grid.registry import get_model_class

    try:
        model = get_model_class(entity_type)
    except Exception as error:  # an unregistered type has no declaration to key by
        raise UnkeyableRunnerError(f"{entity_type!r} is not a registered entity type, so it cannot be referenced.") from error
    declared = getattr(model, "NATURAL_KEY", None)
    if not isinstance(declared, tuple) or not declared:
        raise UnkeyableRunnerError(
            f"{entity_type!r} declares no natural key, so a node of it cannot be referenced; "
            "a reference is never built from an entity id."
        )
    return model, declared


def runner_ref(entity_type: str, natural_key: Mapping[str, Any]) -> str:
    """The reference of the node that runs a program, for ``program.runs_on``.

    Refuses (:class:`UnkeyableRunnerError`) a type that is unregistered, declares no natural key or is keyless, and
    (``ValueError``) a key whose entries are not exactly the type's ``NATURAL_KEY`` or that holds a null. Values are
    put in the spelling the type stores (its ``normalize_natural_key``), so the reference matches the stored row's.
    """
    model, declared = _declared_key(entity_type)
    values = {str(k): v for k, v in natural_key.items()}
    if set(values) != set(declared):
        raise ValueError(
            f"a reference to {entity_type!r} carries exactly its natural key entries {list(declared)}; got {sorted(values)}."
        )
    if any(v is None for v in values.values()):
        raise ValueError(f"a reference to {entity_type!r} has a null key entry, so it names no one node.")
    return node_ref(entity_type, model.normalize_natural_key(values))


def reference_problem(ref: Any) -> str | None:
    """Why ``ref`` is not the canonical reference of a keyable node, or ``None`` when it is."""
    if not isinstance(ref, str) or not ref:
        return "runs_on is required: the reference of the node that runs this program."
    try:
        parsed = json.loads(ref)
    except ValueError:
        return "runs_on must be a node reference, {\"type\": ..., \"key\": {...}} as JSON."
    if (
        not isinstance(parsed, dict)
        or set(parsed) != {"type", "key"}
        or not isinstance(parsed["type"], str)
        or not isinstance(parsed["key"], dict)
    ):
        return "runs_on must be a node reference, {\"type\": ..., \"key\": {...}} as JSON."
    try:
        canonical = runner_ref(parsed["type"], parsed["key"])
    except ValueError as error:  # UnkeyableRunnerError included
        return str(error)
    if canonical != ref:
        return f"runs_on is not in the canonical spelling; write {canonical!r} (computing_core.references.runner_ref)."
    return None
