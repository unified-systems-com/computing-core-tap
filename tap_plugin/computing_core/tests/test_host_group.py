"""Tests for ``host_group`` and ``MEMBER_OF_HOST_GROUP`` (req-computing-core-host-group).

A host group is keyed ``(tap.computing.host_group_type, stable_id)`` like ``host``; the group type is
an open dimension with one documented convention, ``aws-autoscaling-group``, whose ``stable_id`` is
the Auto Scaling group's ARN. A host joins a group by a reference edge, member -> group. Ruled by
George 2026-12-10 (stackarmor_vdr critical path, Q6b).
"""

import json
from pathlib import Path

import pytest
import tap_plugin.computing_core.models as computing  # noqa: F401 — trigger model registration

from tap_grid.constraints import EdgePropertyValidationError, InvalidEdgeError
from tap_grid.models import Edge, Entity
from tap_grid.registry import get_model_class
from tap_grid.services import create_edge, delete_node
from tap_plugin.computing_core.key_dimensions import (
    AWS_AUTOSCALING_GROUP,
    AWS_TAG,
    HOST_GROUP_TYPE,
    HOST_GROUP_TYPE_ENTRY,
    aws_tag_group_stable_id,
)
from tap_plugin.computing_core.tests.conftest import create_node, dimension_view

GROUP = "computing_core__host_group"
HOST = "computing_core__host"
EDGE = "MEMBER_OF_HOST_GROUP__computing_core"
PACKAGE = Path(__file__).resolve().parent.parent

ASG_NAME = "web-asg"
ASG_ARN = (
    "arn:aws:autoscaling:us-east-1:123456789012:autoScalingGroup:"
    "930d940e-891e-4781-a11a-7b0acd480f03:autoScalingGroupName/" + ASG_NAME
)
ASG = {"host_group_type": AWS_AUTOSCALING_GROUP, "stable_id": ASG_ARN, "name": ASG_NAME}


def _create(type_slug: str, payload: dict):
    """Create a node via the service layer and return the typed domain object."""
    result = create_node(type_slug, payload)
    assert result.success, f"create_node failed: {result.errors}"
    return get_model_class(type_slug).objects.get(entity=Entity.objects.get(pk=result.entity_id))


def _host(stable_id: str):
    return _create(HOST, {"host_type": "aws-ec2", "stable_id": stable_id})


@pytest.mark.spec("req-computing-core-host-group-1")
@pytest.mark.django_db
class TestHostGroupIdentity:
    def test_the_key_is_group_type_then_stable_id(self):
        assert get_model_class(GROUP).NATURAL_KEY == (HOST_GROUP_TYPE_ENTRY, "stable_id")

    def test_create_and_display(self):
        node = _create(GROUP, ASG)
        node.entity.refresh_from_db()
        assert node.entity.name == ASG_NAME
        assert (node.host_group_type(), node.stable_id) == (AWS_AUTOSCALING_GROUP, ASG_ARN)
        assert dimension_view(node.entity).get("tap.computing") == "host"
        assert dimension_view(node.entity).get(HOST_GROUP_TYPE) == AWS_AUTOSCALING_GROUP

    def test_name_falls_back_to_stable_id(self):
        node = _create(GROUP, {"host_group_type": "assert-for-test", "stable_id": "g-1"})
        node.entity.refresh_from_db()
        assert node.entity.name == "g-1"

    @pytest.mark.parametrize("missing", ["host_group_type", "stable_id"])
    def test_key_fields_required(self, missing):
        payload = {k: v for k, v in ASG.items() if k != missing}
        assert not create_node(GROUP, payload).success

    def test_the_same_type_and_stable_id_resolve_to_one_node_across_a_rename(self):
        node = _create(GROUP, ASG)
        node.name = "web-asg-renamed"
        node.save()
        model = get_model_class(GROUP)
        found = model.find_existing(**{HOST_GROUP_TYPE_ENTRY: AWS_AUTOSCALING_GROUP, "stable_id": ASG_ARN})
        assert found.pk == node.pk
        assert model.objects.filter(stable_id=ASG_ARN).count() == 1

    def test_another_group_type_with_the_same_stable_id_is_another_group(self):
        _create(GROUP, ASG)
        model = get_model_class(GROUP)
        assert model.find_existing(**{HOST_GROUP_TYPE_ENTRY: "another-type", "stable_id": ASG_ARN}) is None
        other = _create(GROUP, {**ASG, "host_group_type": "another-type"})
        assert model.find_existing(**{HOST_GROUP_TYPE_ENTRY: "another-type", "stable_id": ASG_ARN}).pk == other.pk


@pytest.mark.spec("req-computing-core-host-group-2")
class TestTheGroupTypeIsOpen:
    """The dimension declares no values; a group type nobody has documented yet is not refused."""

    def _seeded(self) -> dict:
        seed = json.loads((PACKAGE / "grift" / "dimension.grift.json").read_text(encoding="utf-8"))
        (node,) = [n["node"] for b in seed["batches"] for n in b["nodes"] if n["node"]["name"] == HOST_GROUP_TYPE]
        return node

    def test_the_seed_declares_no_values_and_is_usable_in_keys(self):
        node = self._seeded()
        assert node.get("values") is None
        assert node.get("usable_in_keys") is True

    def test_it_documents_exactly_the_ruled_conventions(self):
        from tap_plugin.computing_core.key_dimensions import HOST_GROUP_TYPES

        assert HOST_GROUP_TYPES == (AWS_AUTOSCALING_GROUP, AWS_TAG)
        for convention in HOST_GROUP_TYPES:
            assert f"{convention} (" in self._seeded()["description"], convention

    @pytest.mark.spec("req-computing-core-host-group-3")
    @pytest.mark.django_db
    def test_an_id_past_the_btree_entry_cap_is_stored_and_found(self):
        """A btree entry is capped near 2704 bytes; the declared hash index has no cap (AI review, PR 128)."""
        assert get_model_class(GROUP)._meta.indexes[0].__class__.__name__ == "HashIndex"
        stable_id = "é" * 2000  # 4000 bytes in UTF-8
        assert create_node(GROUP, {"host_group_type": "some-future-type", "stable_id": stable_id}).success
        found = get_model_class(GROUP).find_existing(**{HOST_GROUP_TYPE_ENTRY: "some-future-type", "stable_id": stable_id})
        assert found is not None and found.stable_id == stable_id

    @pytest.mark.django_db
    def test_an_undocumented_group_type_is_accepted_and_unchecked(self):
        assert create_node(GROUP, {"host_group_type": "some-future-type", "stable_id": "any shape at all"}).success


@pytest.mark.spec("req-computing-core-host-group-3")
@pytest.mark.django_db
class TestAutoScalingGroupArn:
    """An ``aws-autoscaling-group`` group's stable_id is the Auto Scaling group's ARN."""

    @pytest.mark.parametrize(
        "arn",
        [
            ASG_ARN,
            # GovCloud and China partitions
            ASG_ARN.replace("arn:aws:", "arn:aws-us-gov:").replace("us-east-1", "us-gov-west-1"),
            ASG_ARN.replace("arn:aws:", "arn:aws-cn:").replace("us-east-1", "cn-north-1"),
            # a group name with spaces and punctuation, which AWS allows
            ASG_ARN.replace(ASG_NAME, "prod web (blue) #2"),
        ],
    )
    def test_an_asg_arn_is_accepted(self, arn):
        assert create_node(GROUP, {**ASG, "stable_id": arn}).success

    @pytest.mark.parametrize(
        "bad",
        [
            ASG_NAME,  # the group's name alone is not its identifier
            ASG_ARN.replace(":autoscaling:", ":ec2:"),  # another service
            ASG_ARN.replace("123456789012", "12345"),  # not a 12-digit account
            ASG_ARN.replace("930d940e-891e-4781-a11a-7b0acd480f03", "not-a-uuid"),
            ASG_ARN.rsplit("/", 1)[0] + "/",  # no group name
            ASG_ARN.replace("autoScalingGroupName/", "autoScalingGroupName:"),
            "x" + ASG_ARN,  # anchored at the start
        ],
    )
    def test_anything_but_an_asg_arn_is_refused(self, bad):
        assert not create_node(GROUP, {**ASG, "stable_id": bad}).success

    def test_a_1600_character_arn_is_kept_whole(self):
        """AWS documents an ARN of up to 1600 characters; the id is stored whole, never cut."""
        prefix = ASG_ARN.rsplit("/", 1)[0] + "/"
        arn = prefix + "n" * (1600 - len(prefix))
        node = _create(GROUP, {"host_group_type": AWS_AUTOSCALING_GROUP, "stable_id": arn})
        node.refresh_from_db()
        assert node.stable_id == arn
        found = get_model_class(GROUP).find_existing(**{HOST_GROUP_TYPE_ENTRY: AWS_AUTOSCALING_GROUP, "stable_id": arn})
        assert found.pk == node.pk
        node.entity.refresh_from_db()
        assert node.entity.name == arn[: len(node.entity.name)]  # only the display projection is clamped


@pytest.mark.spec("req-computing-core-host-group-3")
class TestAwsTagStableId:
    """``aws-tag``: ``<Key>=<Value>`` with ``%`` and ``=`` encoded in the key only (George 2026-12-10, Q12, Q15)."""

    @pytest.mark.parametrize(
        ("key", "value", "expected"),
        [
            ("env", "prod", "env=prod"),
            ("team=a", "web", "team%3Da=web"),  # a key holding `=`: the first literal `=` still separates
            ("team", "a=web", "team=a=web"),  # a value holding `=` stays as written
            ("50%", "x", "50%25=x"),
            ("a%3Db", "x", "a%253Db=x"),  # an already-encoded-looking key is not confused with `a=b`
            ("env", "", "env="),  # AWS allows an empty value
        ],
    )
    def test_the_encoding(self, key, value, expected):
        assert aws_tag_group_stable_id(key, value) == expected

    def test_two_tags_that_join_alike_are_two_ids(self):
        """Without encoding, `a=b`/`c` and `a`/`b=c` would both read `a=b=c`."""
        assert aws_tag_group_stable_id("a=b", "c") != aws_tag_group_stable_id("a", "b=c")

    def test_an_empty_key_is_refused(self):
        with pytest.raises(ValueError):
            aws_tag_group_stable_id("", "x")


@pytest.mark.spec("req-computing-core-host-group-3")
@pytest.mark.django_db
class TestAwsTagGroup:
    def test_a_tag_group_round_trips(self):
        stable_id = aws_tag_group_stable_id("team=a", "web")
        node = _create(GROUP, {"host_group_type": AWS_TAG, "stable_id": stable_id, "name": "team=a=web"})
        node.entity.refresh_from_db()
        assert (node.stable_id, node.name, node.entity.name) == ("team%3Da=web", "team=a=web", "team=a=web")

    def test_the_longest_tag_round_trips_whole(self):
        """AWS allows a 128-character key and a 256-character value; both here hold `=`, so the id runs past 385."""
        key = ("k=" * 64)[:128]
        value = ("v=" * 128)[:256]
        stable_id = aws_tag_group_stable_id(key, value)
        assert len(stable_id) > 385
        name = f"{key}={value}"
        node = _create(GROUP, {"host_group_type": AWS_TAG, "stable_id": stable_id, "name": name})
        node.refresh_from_db()
        assert (node.stable_id, node.name) == (stable_id, name)
        found = get_model_class(GROUP).find_existing(**{HOST_GROUP_TYPE_ENTRY: AWS_TAG, "stable_id": stable_id})
        assert found.pk == node.pk
        # the separator is the first literal `=`; the key decodes back exactly
        encoded_key, decoded_value = stable_id.split("=", 1)
        assert encoded_key.replace("%3D", "=").replace("%25", "%") == key
        assert decoded_value == value

    @pytest.mark.parametrize("bad", ["env", "=prod", "50%=x", "a%41=x", "a%3=x"])
    def test_an_id_that_is_not_an_encoded_tag_is_refused(self, bad):
        assert not create_node(GROUP, {"host_group_type": AWS_TAG, "stable_id": bad}).success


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
        host, group = _host("i-0abc"), _create(GROUP, ASG)
        edge = create_edge(host.entity, group.entity, EDGE)
        assert dimension_view(edge.entity).get("tap.computing") == "host"

    def test_a_host_may_be_in_several_groups(self):
        host = _host("i-0abc")
        a = _create(GROUP, ASG)
        b = _create(GROUP, {"host_group_type": "another-type", "stable_id": "g-2"})
        create_edge(host.entity, a.entity, EDGE)
        create_edge(host.entity, b.entity, EDGE)
        assert Edge.objects.filter(edge_type=EDGE, from_entity=host.entity).count() == 2

    def test_the_edge_carries_no_properties(self):
        host, group = _host("i-0abc"), _create(GROUP, ASG)
        with pytest.raises(EdgePropertyValidationError):
            create_edge(host.entity, group.entity, EDGE, {"desired": True})

    def test_a_group_is_not_a_member_of_a_host(self):
        host, group = _host("i-0abc"), _create(GROUP, ASG)
        with pytest.raises(InvalidEdgeError):
            create_edge(group.entity, host.entity, EDGE)

    def test_retiring_a_group_ends_its_memberships_and_leaves_its_hosts(self):
        host, group = _host("i-0abc"), _create(GROUP, ASG)
        member = create_edge(host.entity, group.entity, EDGE)

        assert delete_node(group.entity_id, cascade="contained").success

        host.entity.refresh_from_db()
        assert host.entity.deleted_at is None
        assert Edge.objects.filter(pk=member.pk, entity__deleted_at__isnull=True).count() == 0

    def test_retiring_a_host_leaves_its_groups(self):
        host, group = _host("i-0abc"), _create(GROUP, ASG)
        create_edge(host.entity, group.entity, EDGE)

        assert delete_node(host.entity_id, cascade="contained").success

        group.entity.refresh_from_db()
        assert group.entity.deleted_at is None
