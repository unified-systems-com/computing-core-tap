"""Tests for ``package_stream`` (req-computing-core-package-stream).

A stream is one binary package name as a distribution release ships it from one repository, across
every version: the subject of a distribution vendor's per-package statement. computing_core names no
distributions and no repositories; the values below are examples, not conventions. Ruled by George
via atc2 2026-12-10 (vuln_mosaic VM-6, Q23a).
"""

import secrets

import pytest
import tap_plugin.computing_core.models as computing  # noqa: F401 — trigger model registration
from tap_plugin.computing_core.tests.conftest import create_node, dimension_view

from tap_grid.models import Entity
from tap_grid.registry import get_model_class

STREAM = "computing_core__package_stream"
EXAMPLE = {"ecosystem": "rpm", "distro": "example-os-3", "repository": "main", "name": "examplekernel"}


def _create(payload: dict):
    result = create_node(STREAM, payload)
    assert result.success, f"create_node failed: {result.errors}"
    return get_model_class(STREAM).objects.get(entity=Entity.objects.get(pk=result.entity_id))


@pytest.mark.django_db
class TestPackageStream:
    @pytest.mark.spec("req-computing-core-package-stream-1")
    def test_found_again_by_its_four_key_fields(self):
        node = _create(EXAMPLE)
        model = get_model_class(STREAM)
        assert model.find_existing(**EXAMPLE).pk == node.pk
        assert model.find_existing(**{**EXAMPLE, "distro": "example-os-4"}) is None
        assert model.find_existing(**{**EXAMPLE, "ecosystem": "deb"}) is None
        assert model.find_existing(**{**EXAMPLE, "name": "examplekernel-devel"}) is None

    @pytest.mark.spec("req-computing-core-package-stream-1")
    def test_another_repository_is_another_stream(self):
        """The same software shipped from an optional repository is a separate stream."""
        main = _create(EXAMPLE)
        extra = _create({**EXAMPLE, "repository": "kernel-next"})
        assert main.entity_id != extra.entity_id

    @pytest.mark.spec("req-computing-core-package-stream-2")
    @pytest.mark.parametrize("missing", ["ecosystem", "distro", "repository", "name"])
    def test_key_fields_required(self, missing):
        payload = {k: v for k, v in EXAMPLE.items() if k != missing}
        assert not create_node(STREAM, payload).success

    @pytest.mark.spec("req-computing-core-package-stream-2")
    @pytest.mark.parametrize("field", ["distro", "repository", "name"])
    def test_an_empty_key_field_is_refused(self, field):
        """An empty repository never stands for "the main one": the writer names it."""
        assert not create_node(STREAM, {**EXAMPLE, field: ""}).success

    @pytest.mark.spec("req-computing-core-package-stream-3")
    def test_ecosystem_is_a_purl_type(self):
        assert create_node(STREAM, {**EXAMPLE, "ecosystem": "deb"}).success
        assert not create_node(STREAM, {**EXAMPLE, "ecosystem": "RPM"}).success
        assert not create_node(STREAM, {**EXAMPLE, "ecosystem": ""}).success

    @pytest.mark.spec("req-computing-core-package-stream-4")
    def test_it_holds_the_key_and_nothing_else(self):
        """A stream spans every version: no version, and none of one release's facts."""
        own = {f.name for f in get_model_class(STREAM)._meta.concrete_fields}
        assert {"ecosystem", "distro", "repository", "name"} <= own
        assert not own & {"version", "purl", "cpe", "architecture", "license", "source_document"}

    @pytest.mark.spec("req-computing-core-package-stream-4")
    def test_create_and_display(self):
        node = _create(EXAMPLE)
        node.entity.refresh_from_db()
        assert node.entity.name == "examplekernel (example-os-3, main)"
        assert dimension_view(node.entity).get("tap.computing") == "runtime"

    @pytest.mark.spec("req-computing-core-package-stream-5")
    def test_declares_no_edges(self):
        model = get_model_class(STREAM)
        assert not getattr(model, "OUTBOUND_EDGES", [])
        assert not getattr(model, "INBOUND_EDGES", [])
        assert not getattr(model, "CONTAINMENT_EDGES", ())

    @pytest.mark.spec("req-computing-core-package-stream-6")
    @pytest.mark.parametrize("field", ["distro", "repository"])
    def test_a_long_distro_or_repository_is_stored_and_found_again(self, field):
        """No btree holds these columns: an incompressible value past the ~2.7 KB entry cap still stores."""
        long_value = secrets.token_hex(4096)  # 8192 random hex characters: no compression brings it under the cap
        payload = {**EXAMPLE, field: long_value}
        node = _create(payload)
        assert get_model_class(STREAM).find_existing(**payload).pk == node.pk
        node.entity.refresh_from_db()
        assert len(node.entity.name) <= 255  # the label is clamped; the key keeps the whole value
        assert getattr(node, field) == long_value
