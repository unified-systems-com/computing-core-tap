"""A file is identified by the node that holds its path and the path (computing-core-tap#172, Q468 ii).

``/usr/bin/x`` in two containers is two files. A file with no known container is refused, not keyed empty. The
``CONTAINS_FILE`` edge from the container is navigation, not identity.
"""

import pytest
from tap_plugin.computing_core.models import File
from tap_plugin.computing_core.references import node_ref
from tap_plugin.computing_core.tests.conftest import create_node

from tap_grid.exceptions import InvalidEdgeError
from tap_grid.models import Entity
from tap_grid.services import create_edge

HOST_TYPE = "dimension:tap.computing.host_type"
CONTAINER_A = node_ref("computing_core__host", {HOST_TYPE: "assert", "stable_id": "container-a"})
CONTAINER_B = node_ref("computing_core__host", {HOST_TYPE: "assert", "stable_id": "container-b"})


def _file(path: str, contained_in: str) -> object:
    return create_node("computing_core__file", {"file_path": path, "contained_in": contained_in})


@pytest.mark.django_db
class TestFileIdentity:
    @pytest.mark.spec("req-computing-core-file-identity-1")
    def test_the_key_is_the_container_and_the_path(self) -> None:
        assert File.NATURAL_KEY == ("contained_in", "file_path")

    @pytest.mark.spec("req-computing-core-file-identity-1")
    def test_the_same_path_in_two_containers_is_two_files(self) -> None:
        a = _file("/usr/bin/x", CONTAINER_A)
        b = _file("/usr/bin/x", CONTAINER_B)
        assert a.success and b.success, (a.errors, b.errors)
        assert a.entity_id != b.entity_id

    @pytest.mark.spec("req-computing-core-file-identity-1")
    def test_the_same_container_and_path_is_the_same_file(self) -> None:
        first = _file("/usr/bin/x", CONTAINER_A)
        assert first.success, first.errors
        found = File.find_existing(contained_in=CONTAINER_A, file_path="/usr/bin/x")
        assert found is not None and found.file_path == "/usr/bin/x" and found.contained_in == CONTAINER_A

    @pytest.mark.spec("req-computing-core-file-identity-2")
    @pytest.mark.parametrize("contained_in", ["", "   "], ids=["empty", "blank"])
    def test_a_file_with_no_known_container_is_refused(self, contained_in: str) -> None:
        result = _file("/etc/ssh/sshd_config", contained_in)
        assert not result.success, "a container-less file was stored"

    @pytest.mark.spec("req-computing-core-file-identity-2")
    def test_a_file_with_no_contained_in_field_at_all_is_refused(self) -> None:
        result = create_node("computing_core__file", {"file_path": "/etc/ssh/sshd_config"})
        assert not result.success, "a file without contained_in was stored"

    @pytest.mark.spec("req-computing-core-file-identity-2")
    def test_a_contained_in_that_is_not_a_reference_is_refused(self) -> None:
        result = _file("/etc/ssh/sshd_config", "not a reference")
        assert not result.success, "a non-reference contained_in was stored"

    @pytest.mark.spec("req-computing-core-file-identity-3")
    @pytest.mark.spec("req-computing-core-file-identity-3")
    def test_the_container_edge_only_ends_at_a_file(self) -> None:
        host = create_node("computing_core__host", {"host_type": "assert", "stable_id": "container-a", "kind": "container"})
        other = create_node("computing_core__host", {"host_type": "assert", "stable_id": "container-b", "kind": "container"})
        assert host.success and other.success, (host.errors, other.errors)
        with pytest.raises(InvalidEdgeError):
            create_edge(
                Entity.objects.get(pk=host.entity_id),
                Entity.objects.get(pk=other.entity_id),
                "CONTAINS_FILE__computing_core",
                {},
            )

    @pytest.mark.spec("req-computing-core-file-identity-3")
    def test_a_container_edge_places_the_file_without_being_its_identity(self) -> None:
        host = create_node("computing_core__host", {"host_type": "assert", "stable_id": "container-a", "kind": "container"})
        assert host.success, host.errors
        file_node = _file("/usr/bin/x", CONTAINER_A)
        assert file_node.success, file_node.errors
        edge = create_edge(
            Entity.objects.get(pk=host.entity_id),
            Entity.objects.get(pk=file_node.entity_id),
            "CONTAINS_FILE__computing_core",
            {},
        )
        assert edge.from_entity_id == host.entity_id and edge.to_entity_id == file_node.entity_id
