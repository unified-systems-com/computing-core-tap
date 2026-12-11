"""The dimension seed (req-computing-core-dimensions-4 .. -10).

Dimension nodes are declared before anything stamps them, never minted on demand (George
2026-11-12, aws-build Q50): a key with no node is how a grid fills with misspelled dimensions.
So every key this plugin stamps, and the two scope dimensions its keyed types will use, must be
in the seed with a fixed id.
"""

import json
import uuid
from pathlib import Path

import pytest
import tap_plugin.computing_core.models as computing  # noqa: F401 — trigger model registration

from tap_grid.grift import grift_import
from tap_grid.models import Dimension

SEED = Path(__file__).resolve().parent.parent / "grift" / "dimension.grift.json"
EXPECTED = {
    "tap.computing": "019dd143-3e8f-73e4-b0fa-e69fcf3ab3ac",
    "tap.web": "019e73e6-6da5-7377-8771-677adb59bc0a",
    "tap.computing.network_name": "01a1d108-d78a-71af-ac0d-4412bd3c7ed3",
    "tap.computing.host": "01a1d108-d78a-71af-ac0d-44131c0156fc",
    "tap.computing.kubernetes_cluster": "01a1d123-20bd-74a1-b989-38bc18f4ad43",
    "tap.computing.kubernetes_namespace": "01a1d123-20bd-74a1-b989-38bd1ffcd823",
    # A cloud plugin's earlier cloud dimension node: computing_core owns the cloud dimension and keeps its id (Q56).
    "tap.computing.cloud": "019dd143-3e8f-73e4-b0fa-e62ac923065d",
    # The kind of credential a thing is (George 2026-11-23, aws-build Q146; computing-core#97).
    "tap.computing.credential": "01a208da-cf75-76a8-af79-420c154a440f",
    # The identity dimensions that replace the realm columns (unified-systems-com/tap#1355).
    "tap.computing.host_type": "01a20e6d-2ef0-7a91-b27d-d56e95fc90a1",
    "tap.computing.kubernetes_cluster_type": "01a20e6d-2ef0-7cbf-82f7-585a9a306351",
    # The host group's identity dimension (George 2026-12-10, stackarmor_vdr critical path Q6b).
    "tap.computing.host_group_type": "01a26167-a2e5-71ef-8dd3-0557d4eed4dd",
}

CREDENTIAL = "tap.computing.credential"
# The documented kinds (Q146b, plus mfa_device from Q151d), in the order the seed's description lists them.
# The dimension is open (Q151a): these are its vocabulary, not a bound. A new kind is documented here and in
# the seed's description together.
CREDENTIAL_KINDS = [
    "access_key",
    "password",
    "ssh_key",
    "certificate",
    "api_key",
    "token",
    "crypto_key",
    "secret_store",
    "mfa_device",
]
# Every computing_core type that is a credential, and its kind (Q146c).
CREDENTIAL_TYPES = {
    "computing_core__private_key": "crypto_key",
    "computing_core__public_key": "crypto_key",
}


def _seed() -> dict:
    return json.loads(SEED.read_text(encoding="utf-8"))


def _nodes() -> list[dict]:
    return [node for batch in _seed()["batches"] for node in batch["nodes"]]


class TestTheSeedDocument:
    def test_it_names_each_dimension_with_its_fixed_id(self) -> None:
        declared = {node["node"]["name"]: node["entity"]["entity_id"] for node in _nodes()}
        assert declared == EXPECTED

    def test_ids_are_uuids_and_names_agree(self) -> None:
        for node in _nodes():
            assert node["entity"]["entity_type"] == "dimension"
            assert node["entity"]["name"] == node["node"]["name"]
            assert node["node"]["description"].strip()
            uuid.UUID(node["entity"]["entity_id"])

    def test_every_key_the_plugin_stamps_has_a_node(self) -> None:
        """Each DEFAULT_DIMENSIONS key on a computing_core model is declared in the seed."""
        from django.apps import apps

        stamped = set()
        for model in apps.get_app_config("computing_core").get_models():
            stamped |= set(getattr(model, "DEFAULT_DIMENSIONS", {}) or {})
        declared = {node["node"]["name"] for node in _nodes()}
        assert stamped, "no computing_core model declares DEFAULT_DIMENSIONS"
        assert stamped <= declared, f"stamped but undeclared: {sorted(stamped - declared)}"


def _node(name: str) -> dict:
    (found,) = [node for node in _nodes() if node["node"]["name"] == name]
    return found


class TestTheCredentialDimension:
    """req-computing-core-dimensions-10: one open dimension names the kind of credential."""

    def test_it_is_open_so_it_declares_no_values(self) -> None:
        """Q151a: the kinds are a documented vocabulary, not a bound, so the node lists no values."""
        assert "values" not in _node(CREDENTIAL)["node"]

    def test_it_is_a_label_never_a_key_and_never_empty(self) -> None:
        node = _node(CREDENTIAL)["node"]
        assert not node.get("usable_in_keys", False)
        assert not node.get("empty_is_meaningful", False)

    def test_its_description_documents_every_kind(self) -> None:
        description = _node(CREDENTIAL)["node"]["description"]
        for kind in CREDENTIAL_KINDS:
            assert f"{kind} (" in description, kind

    def test_exactly_the_key_types_are_credentials(self) -> None:
        """private_key and public_key carry crypto_key beside their storage tag; no other type is tagged."""
        from django.apps import apps

        tagged = {}
        for model in apps.get_app_config("computing_core").get_models():
            defaults = getattr(model, "DEFAULT_DIMENSIONS", {}) or {}
            if CREDENTIAL in defaults:
                tagged[model.ENTITY_TYPE] = defaults[CREDENTIAL]
                assert defaults.get("tap.computing") == "storage", model.ENTITY_TYPE
        assert tagged == CREDENTIAL_TYPES


@pytest.mark.django_db
class TestTheSeedImports:
    def test_the_seed_lands_every_node(self) -> None:
        result = grift_import(_seed())
        assert result.success, result
        for name, entity_id in EXPECTED.items():
            node = Dimension.objects.get(entity_id=entity_id)
            assert node.name == name

    def test_reimporting_the_seed_is_idempotent(self) -> None:
        assert grift_import(_seed()).success
        assert grift_import(_seed()).success
        assert Dimension.objects.filter(entity_id__in=list(EXPECTED.values())).count() == len(EXPECTED)

    def test_it_lands_open_with_its_kinds_documented(self) -> None:
        """Q151a: the imported row carries no values, and its description documents every kind."""
        assert grift_import(_seed()).success
        landed = Dimension.objects.get(entity_id=EXPECTED[CREDENTIAL])
        assert not landed.values
        for kind in CREDENTIAL_KINDS:
            assert f"{kind} (" in landed.description, kind

    def test_a_private_key_lands_tagged_crypto_key(self) -> None:
        from tap_grid.services import create_node
        from tap_plugin.computing_core.models.private_key import PrivateKey
        from tap_plugin.computing_core.tests.conftest import dimension_view

        assert grift_import(_seed()).success
        result = create_node("computing_core__private_key", {"name": "deploy", "algorithm": "ed25519"})
        assert result.success, result.errors
        node = PrivateKey.objects.get(entity__pk=result.entity_id)
        shown = dimension_view(node.entity)
        assert shown.get("tap.computing") == "storage"
        assert shown.get(CREDENTIAL) == "crypto_key"


@pytest.mark.spec("req-computing-core-dimensions-11")
class TestIdentityDimensions:
    """Every dimension a computing_core key names is seeded usable_in_keys (unified-systems-com/tap#1355)."""

    def test_every_keyed_dimension_is_usable_in_keys(self) -> None:
        from tap_grid.natural_key import dimension_name, keyed_dimension_entries
        from tap_grid.registry import get_model_class, list_entity_types

        seeded = {node["node"]["name"]: node["node"] for node in _nodes()}
        keyed = {
            dimension_name(entry)
            for entity_type in list_entity_types()
            if entity_type.startswith("computing_core__")
            for entry in keyed_dimension_entries(get_model_class(entity_type))
        }
        assert keyed == {
            "tap.computing.host_type",
            "tap.computing.kubernetes_cluster_type",
            "tap.computing.host_group_type",
            "tap.computing.host",
            "tap.computing.network_name",
        }
        for name in keyed:
            assert seeded[name].get("usable_in_keys") is True, name

    def test_the_type_dimensions_are_open_and_document_their_conventions(self) -> None:
        """Open lists with TAP conventions, never closed ones (George 2026-11-24, dimensional-reload Q4c)."""
        from tap_plugin.computing_core.key_dimensions import HOST_TYPES, KUBERNETES_CLUSTER_TYPES

        seeded = {node["node"]["name"]: node["node"] for node in _nodes()}
        for name, conventions in (
            ("tap.computing.host_type", HOST_TYPES),
            ("tap.computing.kubernetes_cluster_type", KUBERNETES_CLUSTER_TYPES),
        ):
            assert seeded[name].get("values") is None, f"{name} must stay open"
            for value in conventions:
                assert value in seeded[name]["description"], (name, value)
        assert "realm" not in json.dumps(_seed())
        # The group type is open with no conventions here: the plugin that writes a group type documents it (Q25).
        assert seeded["tap.computing.host_group_type"].get("values") is None
