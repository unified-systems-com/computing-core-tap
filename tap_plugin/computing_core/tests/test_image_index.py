"""An image index lists its platform images (req-computing-core-image-index; George, D2, 2026-12-13)."""

import pytest
import tap_plugin.computing_core.models as computing  # noqa: F401 — trigger model registration
from tap_plugin.computing_core.tests.conftest import create_node

from tap_grid.constraints import InvalidEdgeError
from tap_grid.exceptions import EdgePropertyValidationError
from tap_grid.models import Entity
from tap_grid.registry import get_model_class
from tap_grid.services import create_edge, delete_node

HOST, TAG = "computing_core__host", "computing_core__image_tag"
EDGE = "INDEXES_PLATFORM_IMAGE__computing_core"
INDEX, AMD64, ARM64 = ("sha256:" + c * 64 for c in "abc")


def _image(digest: str):
    result = create_node(HOST, {"host_type": "oci-digest", "stable_id": digest, "kind": "container"})
    assert result.success, result.errors
    return get_model_class(HOST).objects.get(entity_id=result.entity_id)


def _live(node) -> bool:
    return Entity.objects.get(pk=node.entity_id).deleted_at is None


@pytest.mark.django_db
class TestIndexesPlatformImage:
    @pytest.mark.spec("req-computing-core-image-index-1")
    def test_an_index_host_lists_a_platform_image_host(self):
        edge = create_edge(_image(INDEX).entity, _image(AMD64).entity, EDGE)
        assert edge.edge_type == EDGE and edge.properties in ({}, None)

    @pytest.mark.spec("req-computing-core-image-index-1")
    def test_it_takes_no_property(self):
        with pytest.raises(EdgePropertyValidationError, match="platform_architecture"):
            create_edge(_image(INDEX).entity, _image(AMD64).entity, EDGE, {"platform_architecture": "amd64"})

    @pytest.mark.spec("req-computing-core-image-index-1")
    def test_it_is_refused_between_other_types(self):
        tag = create_node(TAG, {"registry": "ghcr.io", "repository": "org/app", "tag": "1"})
        assert tag.success
        with pytest.raises(InvalidEdgeError):
            create_edge(Entity.objects.get(pk=tag.entity_id), _image(AMD64).entity, EDGE)

    @pytest.mark.spec("req-computing-core-image-index-2")
    def test_many_to_many(self):
        index, other_index, amd64, arm64 = _image(INDEX), _image("sha256:" + "d" * 64), _image(AMD64), _image(ARM64)
        for source, target in ((index, amd64), (index, arm64), (other_index, amd64)):
            create_edge(source.entity, target.entity, EDGE)
        from tap_grid.models import Edge

        assert Edge.objects.filter(edge_type=EDGE).count() == 3

    @pytest.mark.spec("req-computing-core-image-index-3")
    def test_neither_end_contains_the_other(self):
        index, amd64 = _image(INDEX), _image(AMD64)
        create_edge(index.entity, amd64.entity, EDGE)
        delete_node(index.entity_id, cascade="contained")
        assert _live(amd64)
        other, arm64 = _image("sha256:" + "e" * 64), _image(ARM64)
        create_edge(other.entity, arm64.entity, EDGE)
        delete_node(arm64.entity_id, cascade="contained")
        assert _live(other)
