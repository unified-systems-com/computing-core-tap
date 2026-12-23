"""The canonical registry host of a container registry key (req-computing-core-registry-1, -2).

Pure: no database. The rule is shared with ``image_tag`` through ``image_reference``, so a registry
and the tags under it join one node.
"""

from __future__ import annotations

import pytest

from tap_plugin.computing_core.image_reference import canonical_registry, canonical_repository


@pytest.mark.parametrize(
    "spelled, canonical",
    [
        ("", "docker.io"),
        ("docker.io", "docker.io"),
        ("index.docker.io", "docker.io"),
        ("registry-1.docker.io", "docker.io"),
        ("ghcr.io", "ghcr.io"),
        ("registry.example:5000", "registry.example:5000"),
    ],
)
def test_registry_host_is_canonical(spelled, canonical):
    assert canonical_registry(spelled) == canonical


def test_a_repository_under_a_registry_joins_the_tags_under_it():
    # The same canonical registry and repository a tag gets, however the writer spelled the name.
    assert canonical_repository("", "nginx") == ("docker.io", "library/nginx")
    assert canonical_repository("index.docker.io", "library/nginx") == ("docker.io", "library/nginx")
    assert canonical_registry("") == canonical_repository("", "nginx")[0]
