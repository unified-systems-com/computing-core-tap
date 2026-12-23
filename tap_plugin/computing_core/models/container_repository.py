"""Container Repository — one repository of images inside one registry."""

from typing import Any, ClassVar

from django.db import models

from tap_grid.event_time import NO_EVENT_TIME
from tap_grid.models import BaseModel
from tap_plugin.computing_core.image_reference import canonical_repository


class ContainerRepository(BaseModel):
    """One repository in one registry: ``ghcr.io/org/app``, keyed ``(registry, repository)``.

    The repository holds manifests, and so images (``STORES_IMAGE``, evidence only). Its tags are
    ``image_tag`` nodes joined by the same canonical registry and repository. The registry is its
    container, through ``CONTAINS_REPOSITORY``.

    ``tag_immutable`` is the one optional fact here: ``true`` means the registry refuses to move an
    existing tag, ``false`` that it allows it, and ``null`` (the default) that it is unknown. Only a
    plugin that knows the registry's setting writes it. Core never infers it from a tag's history
    (``req-computing-core-registry-3``).

    Spec: specs/spec-computing-core-v0.md (req-computing-core-registry).
    """

    ENTITY_TYPE: ClassVar[str] = "computing_core__container_repository"
    ENTITY_NAME: ClassVar[str] = "Container Repository"
    ENTITY_DESCRIPTION: ClassVar[str] = (
        "One repository of container images in a registry, keyed by the registry and the repository path."
    )
    ENTITY_ICON: ClassVar[str] = "container-repository"
    DEFAULT_DIMENSIONS: ClassVar[dict[str, str]] = {"tap.computing": "runtime"}
    NATURAL_KEY: ClassVar[tuple[str, ...]] = ("registry", "repository")
    # No event time: the repository's name holds no time; when an image was pushed is the edge's pushed_at.
    EVENT_TIME: ClassVar[Any] = NO_EVENT_TIME
    DEFAULT_DISPLAY: ClassVar[dict[str, Any]] = {
        "tap_viz": {
            "shape": "round-rectangle",
            "colors": {"fill": "#7FA6BF", "border": "#22394A", "label": "#0B1F2E"},
        }
    }

    # A repository holds manifests: the images are references, never contained.
    OUTBOUND_EDGES: ClassVar[list[dict[str, Any]]] = [
        {"nodes": [{"type": "computing_core__host"}], "edges": [{"type": "STORES_IMAGE__computing_core"}]},
    ]
    # Declared so the grid refuses any other inbound edge: a type that declares nothing is unconstrained.
    INBOUND_EDGES: ClassVar[list[dict[str, Any]]] = [
        {"nodes": [{"type": "computing_core__container_registry"}], "edges": [{"type": "CONTAINS_REPOSITORY__computing_core"}]},
    ]

    FIELD_CRUD_SCHEMA: ClassVar[dict[str, Any]] = {
        # "" is a reference that named no registry: Docker Hub, filled in before the write (normalize_natural_key).
        "registry": {"type": "string", "maxLength": 255},
        "repository": {"type": "string", "minLength": 1, "maxLength": 255},
        # Optional, unknown by default. Written only by a plugin that knows the setting.
        "tag_immutable": {"type": ["boolean", "null"]},
    }
    FIELD_VALIDATION_SCHEMA: ClassVar[dict[str, Any]] = {
        name: {"validation": "jsonschema", "schema": schema}
        for name, schema in FIELD_CRUD_SCHEMA.items()
    }
    CREATE_REQUIRED: ClassVar[list[str]] = ["registry", "repository"]

    registry = models.CharField(
        max_length=255,
        help_text="The registry's host, and port where it has one, in canonical form (docker.io, ghcr.io). Docker Hub is docker.io however the writer spelled it.",
    )
    repository = models.CharField(
        max_length=255,
        help_text="The repository path within the registry, in canonical form (org/app; library/nginx for Docker Hub's official nginx).",
    )
    tag_immutable = models.BooleanField(
        null=True,
        blank=True,
        default=None,
        help_text="Whether the registry refuses to move an existing tag: true, false, or empty when unknown. Written only by a plugin that knows the registry's setting; never inferred.",
    )

    class Meta(BaseModel.Meta):
        db_table = "computing_core__container_repository"

    @classmethod
    def normalize_natural_key(cls, values: dict[str, object]) -> dict[str, object]:
        """The canonical registry and repository, by Docker's rule (``req-computing-core-registry-2``).

        The same rule as ``image_tag``, so a repository and the tags under it join one registry. A
        part that is not a string is left alone, for the lookup to answer "not found" and validation to report.
        """
        registry, repository = values.get("registry"), values.get("repository")
        if not (isinstance(registry, str) and isinstance(repository, str)):
            return values
        canonical_registry_name, canonical_repo = canonical_repository(registry, repository)
        return {**values, "registry": canonical_registry_name, "repository": canonical_repo}

    def get_name(self) -> str:
        return f"{self.registry}/{self.repository}" if self.registry and self.repository else ""

    def __str__(self) -> str:
        return self.get_name()
