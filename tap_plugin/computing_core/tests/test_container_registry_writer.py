"""The planner for a tag's live pointer (req-computing-core-registry-5, -9).

These tests need no database: the planner does no I/O, so each case is a plan checked against the
batch shape the grid's GRIFT importer reads. The database-backed checks (the version check under a
row lock, and the rollback of a failed batch) run on a stack; see the PR body.
"""

from __future__ import annotations

import itertools

import pytest

from tap_plugin.computing_core.container_registry_writer import LiveEdge, plan_tag_pointer

TAG = "tag-entity-0001"
HOST_A = "host-entity-aaaa"
HOST_B = "host-entity-bbbb"
LIVE_EDGE = "edge-entity-live"


def _ids(prefix: str):
    counter = itertools.count(1)
    return lambda: f"{prefix}-{next(counter):04d}"


def _plan(observed_at: str, *, live: LiveEdge | None, host: str = HOST_A):
    return plan_tag_pointer(
        tag_entity_id=TAG,
        host_entity_id=host,
        observed_at=observed_at,
        live=live,
        new_id=_ids("new-edge"),
        batch_id=_ids("batch"),
    )


def _live(observed_at: str = "2026-12-23T10:00:00Z", *, target: str = HOST_A, version: int = 3) -> LiveEdge:
    return LiveEdge(edge_id=LIVE_EDGE, version=version, target_entity_id=target, observed_at=observed_at)


def _live_pointer_edges(batch: dict) -> list[dict]:
    return [e for e in batch["edges"] if e["edge"]["edge_type"] == "RESOLVES_TO_IMAGE__computing_core"]


def test_first_write_creates_one_live_edge_with_no_compare():
    plan = _plan("2026-12-23T10:00:00Z", live=None)

    assert plan.kind == "first"
    assert len(plan.batches) == 1
    (batch,) = plan.batches
    assert "deletes" not in batch
    (edge,) = _live_pointer_edges(batch)
    assert edge["edge"]["from_entity_id"] == TAG
    assert edge["edge"]["to_entity_id"] == HOST_A
    assert edge["edge"]["properties"] == {"observed_at": "2026-12-23T10:00:00Z"}
    assert "entity_expected_version" not in edge["entity"]
    assert plan.loss_batches == ()


def test_later_observation_of_another_digest_moves_the_pointer_under_the_old_version():
    plan = _plan("2026-12-23T11:00:00Z", live=_live(version=7), host=HOST_B)

    assert plan.kind == "move"
    (move,) = plan.batches
    (removal,) = move["deletes"]["edges"]
    assert removal["entity_id"] == LIVE_EDGE
    assert removal["entity_expected_version"] == 7
    (new_edge,) = _live_pointer_edges(move)
    assert new_edge["edge"]["to_entity_id"] == HOST_B
    assert new_edge["edge"]["properties"] == {"observed_at": "2026-12-23T11:00:00Z"}


def test_a_move_refuses_a_tombstoned_old_edge_rather_than_ignoring_it():
    plan = _plan("2026-12-23T11:00:00Z", live=_live(version=7), host=HOST_B)

    (move,) = plan.batches
    assert move["deletes"]["on_tombstoned"] == "error"


def test_a_lost_move_becomes_a_sighting_and_is_never_retried():
    plan = _plan("2026-12-23T11:00:00Z", live=_live(version=7), host=HOST_B)

    (loss,) = plan.loss_batches
    assert _live_pointer_edges(loss) == []
    (sighting,) = loss["edges"]
    assert sighting["edge"]["edge_type"] == "TAGS_IMAGE__computing_core"
    assert sighting["edge"]["to_entity_id"] == HOST_B
    assert sighting["edge"]["properties"] == {"detected_at": "2026-12-23T11:00:00Z"}
    # The plan asks for one attempt; nothing in it loops.
    assert len(plan.batches) == 1 and len(plan.loss_batches) == 1


def test_a_later_observation_of_the_same_digest_is_a_versioned_replace_not_a_delete():
    plan = _plan("2026-12-23T11:00:00Z", live=_live(version=4), host=HOST_A)

    assert plan.kind == "move"
    (refresh,) = plan.batches
    assert "deletes" not in refresh
    (edge,) = _live_pointer_edges(refresh)
    assert edge["entity"]["entity_id"] == LIVE_EDGE
    assert edge["entity"]["entity_expected_version"] == 4
    assert edge["edge"]["properties"] == {"observed_at": "2026-12-23T11:00:00Z"}


def test_an_older_observation_is_a_sighting_only():
    plan = _plan("2026-12-23T09:00:00Z", live=_live(), host=HOST_B)

    assert plan.kind == "older"
    assert all(_live_pointer_edges(b) == [] for b in plan.batches)
    (sighting,) = plan.batches[0]["edges"]
    assert sighting["edge"]["edge_type"] == "TAGS_IMAGE__computing_core"
    assert sighting["edge"]["properties"] == {"detected_at": "2026-12-23T09:00:00Z"}
    assert plan.loss_batches == ()


def test_the_same_instant_and_digest_changes_nothing():
    plan = _plan("2026-12-23T10:00:00Z", live=_live(), host=HOST_A)

    assert plan.kind == "unchanged"
    assert plan.batches == ()


def test_an_equal_time_with_another_digest_keeps_the_live_edge_and_names_the_conflict():
    plan = _plan("2026-12-23T10:00:00Z", live=_live(), host=HOST_B)

    assert plan.kind == "conflict"
    assert plan.conflict is not None
    assert HOST_A in plan.conflict and HOST_B in plan.conflict  # both digests named, so the log says what clashed
    assert all(_live_pointer_edges(b) == [] for b in plan.batches)
    assert len(plan.batches) == 1


@pytest.mark.parametrize(
    "observed, live_observed",
    [
        ("2026-12-23T10:00:00+02:00", "2026-12-23T08:00:00Z"),  # the same instant, two spellings
    ],
)
def test_instants_compare_by_time_not_by_spelling(observed, live_observed):
    assert _plan(observed, live=_live(live_observed), host=HOST_A).kind == "unchanged"


def test_a_naive_observed_at_is_refused_because_it_cannot_be_ordered():
    with pytest.raises(ValueError, match="needs a zone"):
        _plan("2026-12-23T10:00:00", live=_live())
