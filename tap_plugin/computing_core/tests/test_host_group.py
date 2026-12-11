"""Tests for ``host_group`` and ``MEMBER_OF_HOST_GROUP`` (req-computing-core-host-group).

A host group is keyed ``(tap.computing.host_group_type, stable_id)`` like ``host``; the group type is
an open dimension, and computing_core names no group type and checks no ``stable_id`` shape: the plugin
that writes a group type documents and checks it (George 2026-12-10, Q25). A host joins a group by a
reference edge, member -> group. Ruled by George 2026-12-10 (stackarmor_vdr critical path, Q6b).
"""

import json
from importlib import import_module
from pathlib import Path

import pytest
import tap_plugin.computing_core.models as computing  # noqa: F401 — trigger model registration
from django.db import migrations

from tap_grid.constraints import EdgePropertyValidationError, InvalidEdgeError
from tap_grid.models import Edge, Entity
from tap_grid.registry import get_model_class
from tap_grid.services import create_edge, delete_node
from tap_plugin.computing_core import key_dimensions
from tap_plugin.computing_core.key_dimensions import HOST_GROUP_TYPE, HOST_GROUP_TYPE_ENTRY
from tap_plugin.computing_core.tests.conftest import create_node, dimension_view

GROUP = "computing_core__host_group"
HOST = "computing_core__host"
EDGE = "MEMBER_OF_HOST_GROUP__computing_core"
PACKAGE = Path(__file__).resolve().parent.parent

#: Any group type: computing_core documents none, so a test value stands in for whatever a writer names.
GROUP_TYPE = "example-scaling-group"
GROUP_NAME = "web-pool"
GROUP_ID = "example-authority/" + GROUP_NAME
EXAMPLE = {"host_group_type": GROUP_TYPE, "stable_id": GROUP_ID, "name": GROUP_NAME}


def _create(type_slug: str, payload: dict):
    """Create a node via the service layer and return the typed domain object."""
    result = create_node(type_slug, payload)
    assert result.success, f"create_node failed: {result.errors}"
    return get_model_class(type_slug).objects.get(entity=Entity.objects.get(pk=result.entity_id))


def _host(stable_id: str):
    return _create(HOST, {"host_type": "machine-id", "stable_id": stable_id})


@pytest.mark.spec("req-computing-core-host-group-1")
@pytest.mark.django_db
class TestHostGroupIdentity:
    def test_the_key_is_group_type_then_stable_id(self):
        assert get_model_class(GROUP).NATURAL_KEY == (HOST_GROUP_TYPE_ENTRY, "stable_id")

    def test_create_and_display(self):
        node = _create(GROUP, EXAMPLE)
        node.entity.refresh_from_db()
        assert node.entity.name == GROUP_NAME
        assert (node.host_group_type(), node.stable_id) == (GROUP_TYPE, GROUP_ID)
        assert dimension_view(node.entity).get("tap.computing") == "host"
        assert dimension_view(node.entity).get(HOST_GROUP_TYPE) == GROUP_TYPE

    def test_name_falls_back_to_stable_id(self):
        node = _create(GROUP, {"host_group_type": "assert-for-test", "stable_id": "g-1"})
        node.entity.refresh_from_db()
        assert node.entity.name == "g-1"

    @pytest.mark.parametrize("missing", ["host_group_type", "stable_id"])
    def test_key_fields_required(self, missing):
        payload = {k: v for k, v in EXAMPLE.items() if k != missing}
        assert not create_node(GROUP, payload).success

    def test_the_same_type_and_stable_id_resolve_to_one_node_across_a_rename(self):
        node = _create(GROUP, EXAMPLE)
        node.name = "web-pool-renamed"
        node.save()
        model = get_model_class(GROUP)
        found = model.find_existing(**{HOST_GROUP_TYPE_ENTRY: GROUP_TYPE, "stable_id": GROUP_ID})
        assert found.pk == node.pk
        assert model.objects.filter(stable_id=GROUP_ID).count() == 1

    def test_another_group_type_with_the_same_stable_id_is_another_group(self):
        _create(GROUP, EXAMPLE)
        model = get_model_class(GROUP)
        assert model.find_existing(**{HOST_GROUP_TYPE_ENTRY: "another-type", "stable_id": GROUP_ID}) is None
        other = _create(GROUP, {**EXAMPLE, "host_group_type": "another-type"})
        assert model.find_existing(**{HOST_GROUP_TYPE_ENTRY: "another-type", "stable_id": GROUP_ID}).pk == other.pk


@pytest.mark.spec("req-computing-core-host-group-2")
class TestTheGroupTypeIsOpen:
    """The dimension declares no values and names no group type; any group type and any shape is accepted (Q25)."""

    def _seeded(self) -> dict:
        seed = json.loads((PACKAGE / "grift" / "dimension.grift.json").read_text(encoding="utf-8"))
        (node,) = [n["node"] for b in seed["batches"] for n in b["nodes"] if n["node"]["name"] == HOST_GROUP_TYPE]
        return node

    def test_the_seed_declares_no_values_and_is_usable_in_keys(self):
        node = self._seeded()
        assert node.get("values") is None
        assert node.get("usable_in_keys") is True

    def test_the_seed_says_it_names_no_group_type(self):
        assert "computing_core names no group type" in self._seeded()["description"]

    def test_computing_core_defines_no_group_type_and_no_shape_check(self):
        assert not hasattr(key_dimensions, "HOST_GROUP_TYPES")
        model_module = import_module("tap_plugin.computing_core.models.host_group")
        assert not hasattr(model_module, "STABLE_ID_PATTERNS")
        assert "validate" not in vars(get_model_class(GROUP))

    @pytest.mark.parametrize(
        ("group_type", "stable_id"),
        [
            ("some-future-type", "any shape at all"),
            ("another-type", "env"),
            ("another-type", "=prod"),
            ("another-type", "a:b::c:"),
            ("another-type", "line\nbreak"),
        ],
    )
    @pytest.mark.django_db
    def test_any_group_type_and_any_shape_is_accepted_as_written(self, group_type, stable_id):
        assert create_node(GROUP, {"host_group_type": group_type, "stable_id": stable_id}).success
        found = get_model_class(GROUP).find_existing(**{HOST_GROUP_TYPE_ENTRY: group_type, "stable_id": stable_id})
        assert found is not None and found.stable_id == stable_id


@pytest.mark.spec("req-computing-core-host-group-7")
@pytest.mark.django_db
class TestIdentifiersStoredWhole:
    def test_an_id_past_the_btree_entry_cap_is_stored_and_found(self):
        """A btree entry is capped near 2704 bytes; the declared hash index has no cap (AI review, PR 128)."""
        index = get_model_class(GROUP)._meta.indexes[0]
        assert (index.__class__.__name__, index.name) == ("HashIndex", "nk_computing_core__host_group")
        stable_id = "é" * 2000  # 4000 bytes in UTF-8
        assert create_node(GROUP, {"host_group_type": "some-future-type", "stable_id": stable_id}).success
        found = get_model_class(GROUP).find_existing(**{HOST_GROUP_TYPE_ENTRY: "some-future-type", "stable_id": stable_id})
        assert found is not None and found.stable_id == stable_id

    def test_a_long_name_is_kept_whole_and_only_the_display_is_clamped(self):
        name = "n" * 600
        node = _create(GROUP, {"host_group_type": GROUP_TYPE, "stable_id": "long-name", "name": name})
        node.refresh_from_db()
        node.entity.refresh_from_db()
        assert node.name == name
        assert 0 < len(node.entity.name) <= Entity._meta.get_field("name").max_length < len(name)


def _migration_0005():
    """The 0005 migration class; its module name starts with a digit, so it is imported by name."""
    return import_module("tap_plugin.computing_core.migrations.0005_host_group_generic_help").Migration


@pytest.mark.spec("req-computing-core-host-group-8")
class TestGenericHelpText:
    """Migration 0005 moves only the help text, to wording that names no group type (Q25)."""

    def test_the_migration_changes_only_the_help_text_and_depends_only_on_0004(self):
        migration = _migration_0005()
        assert migration.dependencies == [("computing_core", "0004_host_group_stable_id_help")]
        assert all(isinstance(op, migrations.AlterField) for op in migration.operations)
        assert {(op.model_name, op.name) for op in migration.operations} == {
            ("hostgroup", "stable_id"),
            ("historicalhostgroup", "stable_id"),
            ("hostgroup", "name"),
            ("historicalhostgroup", "name"),
        }

    def test_the_model_help_text_matches_the_migration_and_names_no_group_type(self):
        model = get_model_class(GROUP)
        for op in _migration_0005().operations:
            assert model._meta.get_field(op.name).help_text == op.field.help_text
            assert "group type's own authority" in op.field.help_text


@pytest.mark.spec("req-computing-core-host-group-4")
@pytest.mark.django_db
class TestMembership:
    def test_the_edge_is_declared_host_to_group_with_no_properties(self):
        declared = json.loads((PACKAGE / "edges" / "MEMBER_OF_HOST_GROUP.edge.json").read_text(encoding="utf-8"))
        assert declared["slug"] == EDGE
        assert declared["sources"] == [HOST]
        assert declared["targets"] == [GROUP]
        assert declared["identity"] == {"discriminators": []}
        # Closed and empty, so a property is refused rather than silently stored.
        assert declared["property_schema"] == {"type": "object", "additionalProperties": False, "properties": {}}

    def test_a_host_is_a_member_of_a_group(self):
        host, group = _host("m-1"), _create(GROUP, EXAMPLE)
        edge = create_edge(host.entity, group.entity, EDGE)
        assert dimension_view(edge.entity).get("tap.computing") == "host"

    def test_a_host_may_be_in_several_groups(self):
        host = _host("m-1")
        a = _create(GROUP, EXAMPLE)
        b = _create(GROUP, {"host_group_type": "another-type", "stable_id": "g-2"})
        create_edge(host.entity, a.entity, EDGE)
        create_edge(host.entity, b.entity, EDGE)
        assert Edge.objects.filter(edge_type=EDGE, from_entity=host.entity).count() == 2

    def test_the_edge_carries_no_properties(self):
        host, group = _host("m-1"), _create(GROUP, EXAMPLE)
        with pytest.raises(EdgePropertyValidationError):
            create_edge(host.entity, group.entity, EDGE, {"desired": True})

    def test_a_group_is_not_a_member_of_a_host(self):
        host, group = _host("m-1"), _create(GROUP, EXAMPLE)
        with pytest.raises(InvalidEdgeError):
            create_edge(group.entity, host.entity, EDGE)

    def test_retiring_a_group_ends_its_memberships_and_leaves_its_hosts(self):
        host, group = _host("m-1"), _create(GROUP, EXAMPLE)
        member = create_edge(host.entity, group.entity, EDGE)

        assert delete_node(group.entity_id, cascade="contained").success

        host.entity.refresh_from_db()
        assert host.entity.deleted_at is None
        assert Edge.objects.filter(pk=member.pk, entity__deleted_at__isnull=True).count() == 0

    def test_retiring_a_host_leaves_its_groups(self):
        host, group = _host("m-1"), _create(GROUP, EXAMPLE)
        create_edge(host.entity, group.entity, EDGE)

        assert delete_node(host.entity_id, cascade="contained").success

        group.entity.refresh_from_db()
        assert group.entity.deleted_at is None
