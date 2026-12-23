"""The live pointer of a tag, written through GRIFT against a real grid (req-computing-core-registry-5, -9).

The planner in ``container_registry_writer`` decides the batches; these tests send them through
``grift_import`` and check what the grid holds. They cover: a compare-and-swap move under an unchanged
version, a stale version that rolls the whole batch back, a losing or older observation recorded as a
sighting while the live edge stays put, and history that keeps the earlier target after a move.

The one-live-edge-per-tag guarantee is not tested here: it waits on the owner's ruling (Q328).
"""

import uuid
from dataclasses import dataclass

import pytest
import tap_plugin.computing_core.models as computing  # noqa: F401 — trigger model registration
from tap_plugin.computing_core.container_registry_writer import LiveEdge, plan_tag_pointer

from tap_grid.grift import grift_import
from tap_grid.grift.upgrade import build_header
from tap_grid.models import Edge, Entity
from tap_plugin.computing_core.tests.conftest import create_node

TAG = "computing_core__image_tag"
HOST = "computing_core__host"
LIVE = "RESOLVES_TO_IMAGE__computing_core"
SIGHTED = "TAGS_IMAGE__computing_core"
DIGEST_A = "sha256:" + "a" * 64
DIGEST_B = "sha256:" + "b" * 64
NAME = {"registry": "ghcr.io", "repository": "org/app", "tag": "1.2"}


def _host(digest: str):
    result = create_node(HOST, {"host_type": "oci-digest", "stable_id": digest, "kind": "container", "name": "ghcr.io/org/app:1.2"})
    assert result.success, result.errors
    return result.entity_id


def _tag():
    result = create_node(TAG, NAME)
    assert result.success, result.errors
    return result.entity_id


def _apply(batches: tuple[dict, ...]):
    document = {"_reserved": {}, "batches": list(batches)}
    document["metadata"] = build_header(document)
    return grift_import(document)


def _uuid() -> str:
    return str(uuid.uuid4())


def _plan(tag_id, host_id, observed_at: str, live: LiveEdge | None):
    return plan_tag_pointer(
        tag_entity_id=str(tag_id),
        host_entity_id=str(host_id),
        observed_at=observed_at,
        live=live,
        new_id=_uuid,
        batch_id=_uuid,
    )


def _live_edges(tag_id) -> list[Edge]:
    return list(Edge.objects.filter(edge_type=LIVE, from_entity_id=tag_id, entity__deleted_at__isnull=True))


def _live_edge(tag_id) -> LiveEdge:
    (edge,) = _live_edges(tag_id)
    entity = Entity.objects.get(pk=edge.entity_id)
    return LiveEdge(
        edge_id=str(edge.entity_id),
        version=entity.version,
        target_entity_id=str(edge.to_entity_id),
        observed_at=edge.properties["observed_at"],
    )


def _sightings(tag_id, host_id) -> list[Edge]:
    return list(Edge.objects.filter(edge_type=SIGHTED, from_entity_id=tag_id, to_entity_id=host_id, entity__deleted_at__isnull=True))


@dataclass
class _Scene:
    tag: object
    host_a: object
    host_b: object


@pytest.fixture
def scene(db):
    return _Scene(tag=_tag(), host_a=_host(DIGEST_A), host_b=_host(DIGEST_B))


@pytest.mark.django_db
class TestCompareAndSwapMove:
    def test_a_later_observation_moves_the_pointer_when_the_version_is_unchanged(self, scene):
        first = _plan(scene.tag, scene.host_a, "2026-12-23T10:00:00Z", live=None)
        assert _apply(first.batches).success
        before = _live_edge(scene.tag)

        move = _plan(scene.tag, scene.host_b, "2026-12-23T11:00:00Z", live=before)
        assert move.kind == "move"
        result = _apply(move.batches)

        assert result.success, [e.message for e in result.errors[:3]]
        (after,) = _live_edges(scene.tag)
        assert str(after.to_entity_id) == str(scene.host_b)
        assert after.properties == {"observed_at": "2026-12-23T11:00:00Z"}

    def test_a_stale_version_fails_the_batch_and_nothing_is_half_applied(self, scene):
        assert _apply(_plan(scene.tag, scene.host_a, "2026-12-23T10:00:00Z", live=None).batches).success
        before = _live_edge(scene.tag)
        # Another writer moved the old edge after this writer read it.
        Entity.objects.filter(pk=before.edge_id).update(version=before.version + 1)

        move = _plan(scene.tag, scene.host_b, "2026-12-23T11:00:00Z", live=before)
        result = _apply(move.batches)

        assert not result.success
        assert [e.code for e in result.errors] == ["entity_version_conflict"]
        # Nothing half-applied: the old pointer is live and unchanged, and no new live edge exists.
        (still,) = _live_edges(scene.tag)
        assert str(still.entity_id) == before.edge_id
        assert str(still.to_entity_id) == str(scene.host_a)
        assert not Edge.objects.filter(edge_type=LIVE, from_entity_id=scene.tag, to_entity_id=scene.host_b).exists()

    def test_a_lost_move_is_recorded_as_a_sighting_and_the_live_edge_is_untouched(self, scene):
        assert _apply(_plan(scene.tag, scene.host_a, "2026-12-23T10:00:00Z", live=None).batches).success
        before = _live_edge(scene.tag)
        Entity.objects.filter(pk=before.edge_id).update(version=before.version + 1)

        move = _plan(scene.tag, scene.host_b, "2026-12-23T11:00:00Z", live=before)
        assert not _apply(move.batches).success
        assert _apply(move.loss_batches).success

        assert [str(e.to_entity_id) for e in _live_edges(scene.tag)] == [str(scene.host_a)]
        (sighting,) = _sightings(scene.tag, scene.host_b)
        assert sighting.properties == {"detected_at": "2026-12-23T11:00:00Z"}


@pytest.mark.django_db
class TestOlderObservation:
    def test_an_older_observation_is_a_sighting_and_the_live_edge_is_untouched(self, scene):
        assert _apply(_plan(scene.tag, scene.host_a, "2026-12-23T10:00:00Z", live=None).batches).success
        before = _live_edge(scene.tag)

        older = _plan(scene.tag, scene.host_b, "2026-12-23T09:00:00Z", live=before)
        assert older.kind == "older"
        assert _apply(older.batches).success

        (still,) = _live_edges(scene.tag)
        assert str(still.entity_id) == before.edge_id
        assert str(still.to_entity_id) == str(scene.host_a)
        (sighting,) = _sightings(scene.tag, scene.host_b)
        assert sighting.properties == {"detected_at": "2026-12-23T09:00:00Z"}


@pytest.mark.django_db
class TestHistoryKeepsEarlierTargets:
    def test_after_a_move_the_earlier_target_is_still_on_the_grid_as_a_retired_edge(self, scene):
        assert _apply(_plan(scene.tag, scene.host_a, "2026-12-23T10:00:00Z", live=None).batches).success
        before = _live_edge(scene.tag)
        assert _apply(_plan(scene.tag, scene.host_b, "2026-12-23T11:00:00Z", live=before).batches).success

        old = Edge._base_manager.get(entity_id=before.edge_id)  # the default manager hides tombstoned (retired) edges
        assert str(old.to_entity_id) == str(scene.host_a)
        assert old.entity.deleted_at is not None
        assert old.properties == {"observed_at": "2026-12-23T10:00:00Z"}


@pytest.mark.django_db
class TestCompetingWriter:
    def test_a_move_planned_from_a_view_a_competing_writer_already_retired_is_refused(self, scene):
        assert _apply(_plan(scene.tag, scene.host_a, "2026-12-23T10:00:00Z", live=None).batches).success
        stale = _live_edge(scene.tag)  # the view both writers read
        host_c = _host("sha256:" + "c" * 64)

        # The first writer retires the old edge and creates its new live edge.
        assert _apply(_plan(scene.tag, scene.host_b, "2026-12-23T11:00:00Z", live=stale).batches).success

        # The second writer planned from the same stale view. Its retire half targets an already
        # tombstoned edge; it must be refused as a whole, not create a second live pointer.
        loser = _apply(_plan(scene.tag, host_c, "2026-12-23T12:00:00Z", live=stale).batches)
        assert not loser.success
        assert "removal_target_tombstoned" in [e.code for e in loser.errors]

        (only,) = _live_edges(scene.tag)
        assert str(only.to_entity_id) == str(scene.host_b)
        assert not Edge.objects.filter(edge_type=LIVE, from_entity_id=scene.tag, to_entity_id=host_c).exists()
