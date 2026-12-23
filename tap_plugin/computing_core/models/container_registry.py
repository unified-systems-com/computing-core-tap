"""Container Registry — a registry host that holds repositories of container images."""

from typing import Any, ClassVar

from django.db import models

from tap_grid.event_time import NO_EVENT_TIME
from tap_grid.models import BaseModel
from tap_plugin.computing_core.image_reference import canonical_registry


class ContainerRegistry(BaseModel):
    """A registry, keyed by its canonical host: ``docker.io``, ``ghcr.io``, ``registry.example:5000``.

    Docker Hub is ``docker.io`` however a writer spelled it (``req-computing-core-registry-1``). A
    registry holds repositories (``CONTAINS_REPOSITORY``), and it is the key that repositories and
    image tags are normalised by, so every writer's name for one registry joins one node.

    Spec: specs/spec-computing-core-v0.md (req-computing-core-registry).
    """

    ENTITY_TYPE: ClassVar[str] = "computing_core__container_registry"
    ENTITY_NAME: ClassVar[str] = "Container Registry"
    ENTITY_DESCRIPTION: ClassVar[str] = (
        "A container registry, keyed by its canonical host. It holds repositories of images."
    )
    ENTITY_ICON: ClassVar[str] = "container-registry"
    DEFAULT_DIMENSIONS: ClassVar[dict[str, str]] = {"tap.computing": "runtime"}
    NATURAL_KEY: ClassVar[tuple[str, ...]] = ("registry",)
    # No event time: a registry's name holds no time of its own.
    EVENT_TIME: ClassVar[Any] = NO_EVENT_TIME
    DEFAULT_DISPLAY: ClassVar[dict[str, Any]] = {
        "tap_viz": {
            "shape": "round-rectangle",
            "colors": {"fill": "#4A6F8A", "border": "#22394A", "label": "#FFFFFF"},
        }
    }

    # A registry contains its repositories: a repository's key names its registry.
    OUTBOUND_EDGES: ClassVar[list[dict[str, Any]]] = [
        {"nodes": [{"type": "computing_core__container_repository"}], "edges": [{"type": "CONTAINS_REPOSITORY__computing_core"}]},
    ]

    FIELD_CRUD_SCHEMA: ClassVar[dict[str, Any]] = {
        # "" is a reference that named no registry: Docker Hub, filled in before the write (normalize_natural_key).
        "registry": {"type": "string", "minLength": 1, "maxLength": 255},
    }
    FIELD_VALIDATION_SCHEMA: ClassVar[dict[str, Any]] = {
        name: {"validation": "jsonschema", "schema": schema}
        for name, schema in FIELD_CRUD_SCHEMA.items()
    }
    CREATE_REQUIRED: ClassVar[list[str]] = ["registry"]

    registry = models.CharField(
        max_length=255,
        help_text="The registry's host, and port where it has one, in canonical form (docker.io, ghcr.io, registry.example:5000). Docker Hub is docker.io however the writer spelled it.",
    )

    class Meta(BaseModel.Meta):
        db_table = "computing_core__container_registry"

    @classmethod
    def normalize_natural_key(cls, values: dict[str, object]) -> dict[str, object]:
        """The canonical host (``req-computing-core-registry-1``), applied by core wherever a key is resolved.

        A string that is not a string (a hole is ``None``) is left alone, for the lookup to answer
        "not found" and for validation to report.
        """
        registry = values.get("registry")
        if not isinstance(registry, str):
            return values
        return {**values, "registry": canonical_registry(registry)}

    def get_name(self) -> str:
        return self.registry

    def __str__(self) -> str:
        return self.get_name()
