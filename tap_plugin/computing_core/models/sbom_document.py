"""SBOM document — the record that one software bill of materials existed, never its body."""

import re
from datetime import datetime
from typing import Any, ClassVar

from django.core.exceptions import ValidationError
from django.db import models

from tap_grid.event_time import Moment
from tap_grid.models import BaseModel

#: A SHA-256 digest as 64 lower-case hex characters (req-computing-core-sbom-document-1).
SHA256_HEX_PATTERN = r"^[0-9a-f]{64}\Z"

#: A document format name, lower-case and open (``cyclonedx`` now, ``spdx`` when it is read).
FORMAT_PATTERN = r"^[a-z][a-z0-9-]*\Z"

#: A CycloneDX ``serialNumber`` (``urn:uuid:…``), or empty where the document has none.
SERIAL_NUMBER_PATTERN = r"^(urn:uuid:[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})?\Z"

#: An artifact digest ``<algorithm>:<hex>`` (an image digest ``sha256:…``), or empty.
#: Bounded to the column: at most 31 + 1 + 128 = 160 characters (``subject_digest`` is ``max_length=160``).
SUBJECT_DIGEST_PATTERN = r"^([a-z0-9]{1,31}:[0-9a-f]{1,128})?\Z"

#: An RFC 3339 date-time with a time zone, which is what CycloneDX ``metadata.timestamp`` is.
#: ``format: date-time`` is not enforced by the schema validator, so the shape is spelled out;
#: ``20261015`` is a valid-looking string the column would parse and a reader would misread.
TIMESTAMP_PATTERN = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})\Z"

#: Text with no control character or newline (a failing check, a signer). ``\\Z`` and not ``$``:
#: ``$`` also matches before a trailing newline, which would let ``"x\\n"`` through.
PLAIN_TEXT_PATTERN = r"^[^\x00-\x1f\x7f]*\Z"

#: What parsing found (req-computing-core-file-format-record): ``valid``, ``invalid``, or null for not checked.
PARSE_STATUSES = ("valid", "invalid")
#: sbom.verification.TRANSPORTS, restated because the model module is imported by Django and the sbom package is not.
AUTHENTICATED_TRANSPORTS = ("tls-verified", "plaintext")

#: The largest value a ``PositiveIntegerField`` holds on PostgreSQL.
MAX_COUNTER = 2_147_483_647


class SbomDocument(BaseModel):
    """The record that one SBOM existed: which bytes, which revision of which lineage, who signed.

    Not the SBOM. The document body is not stored on the grid (storing and serving the file is
    tap#1035); ``content_digest`` is how a copy held elsewhere is checked against this record.
    Keyed by that digest alone, so the same bytes are the same node and a rescan that changes any
    byte is a new node. Documents sharing ``(subject_digest, serial_number)`` are one lineage and
    the highest ``revision`` is the current one; earlier revisions are kept.

    ``verified`` is three-state and records an outcome the caller decided: ``True`` verified,
    ``False`` verification ran and failed, ``None`` not checked. ``signer`` is non-empty exactly when
    ``verified`` is ``True``.

    A document draws no edge to the packages it lists. What a host installs is its
    ``INSTALLS_PACKAGE`` edges; ``DESCRIBES_HOST`` joins the document to the host it inventories.

    Spec: specs/spec-computing-core-v0.md (req-computing-core-sbom-document).
    """

    ENTITY_TYPE: ClassVar[str] = "computing_core__sbom_document"
    ENTITY_NAME: ClassVar[str] = "SBOM Document"
    ENTITY_DESCRIPTION: ClassVar[str] = (
        "The record that one software bill of materials existed: the SHA-256 of its exact bytes, its "
        "format and revision, what it described, what generated it and who signed it. It is not the "
        "document: no body and no component list is stored, so the digest is how a copy held "
        "elsewhere is checked against the grid."
    )
    ENTITY_ICON: ClassVar[str] = "sbom-document"
    DEFAULT_DIMENSIONS: ClassVar[dict[str, str]] = {"tap.computing": "runtime"}
    NATURAL_KEY: ClassVar[tuple[str, ...]] = ("content_digest",)
    # Event time: CycloneDX metadata.timestamp, when the document was created, as every writer fills it.
    EVENT_TIME: ClassVar[Moment] = Moment("produced_at", "created")
    DEFAULT_DISPLAY: ClassVar[dict[str, Any]] = {
        "tap_viz": {
            "shape": "rectangle",
            "colors": {"fill": "#7FA0BF", "border": "#4C6C8A", "label": "#FFFFFF"},
        }
    }

    OUTBOUND_EDGES: ClassVar[list[dict[str, Any]]] = [
        {"nodes": [{"type": "computing_core__host"}], "edges": [{"type": "DESCRIBES_HOST__computing_core"}]},
    ]

    # INBOUND_EDGES is deliberately NOT declared. The grid reads an empty list as "no edge may ever
    # arrive" and an undeclared side as open, so a document accepts any edge whose own definition
    # permits it, and a producer's edge to a document (an SBOM-scanner's finding, say) needs no
    # change here (req-computing-core-sbom-document-4). The cost, accepted: nothing on this side
    # refuses DESCRIBES_HOST from one document to another, because the edge definition grants the
    # source and an open target side grants the rest.

    FIELD_CRUD_SCHEMA: ClassVar[dict[str, Any]] = {
        "content_digest": {"type": "string", "pattern": SHA256_HEX_PATTERN},
        "format": {"type": "string", "pattern": FORMAT_PATTERN},
        "spec_version": {"type": "string", "maxLength": 16},
        "serial_number": {"type": "string", "pattern": SERIAL_NUMBER_PATTERN},
        "revision": {"type": "integer", "minimum": 1, "maximum": MAX_COUNTER},
        "subject_digest": {"type": "string", "pattern": SUBJECT_DIGEST_PATTERN},
        "produced_at": {"type": ["string", "null"], "pattern": TIMESTAMP_PATTERN},
        "generator": {"type": "string", "maxLength": 255},
        "component_count": {"type": "integer", "minimum": 0, "maximum": MAX_COUNTER},
        "signer": {"type": "string", "maxLength": 512, "pattern": PLAIN_TEXT_PATTERN},
        "verified": {"type": ["boolean", "null"]},
        "verification_note": {"type": "string", "maxLength": 255, "pattern": PLAIN_TEXT_PATTERN},
        "authenticated_source": {"type": "string", "maxLength": 512, "pattern": PLAIN_TEXT_PATTERN},
        "authenticated_transport": {"type": "string", "enum": ["", *AUTHENTICATED_TRANSPORTS]},
        "parse_status": {"type": ["string", "null"], "enum": [*PARSE_STATUSES, None]},
        "parse_note": {"type": "string", "maxLength": 255, "pattern": PLAIN_TEXT_PATTERN},
    }
    FIELD_VALIDATION_SCHEMA: ClassVar[dict[str, Any]] = {
        "content_digest": {"validation": "jsonschema", "schema": {"type": "string", "pattern": SHA256_HEX_PATTERN}},
        "format": {"validation": "jsonschema", "schema": {"type": "string", "pattern": FORMAT_PATTERN}},
        "spec_version": {"validation": "jsonschema", "schema": {"type": "string", "maxLength": 16}},
        "serial_number": {
            "validation": "jsonschema",
            "schema": {"type": "string", "pattern": SERIAL_NUMBER_PATTERN},
        },
        "revision": {"validation": "jsonschema", "schema": {"type": "integer", "minimum": 1, "maximum": MAX_COUNTER}},
        "subject_digest": {
            "validation": "jsonschema",
            "schema": {"type": "string", "pattern": SUBJECT_DIGEST_PATTERN},
        },
        "produced_at": {"validation": "function"},
        "generator": {"validation": "jsonschema", "schema": {"type": "string", "maxLength": 255}},
        "component_count": {
            "validation": "jsonschema",
            "schema": {"type": "integer", "minimum": 0, "maximum": MAX_COUNTER},
        },
        "signer": {
            "validation": "jsonschema",
            "schema": {"type": "string", "maxLength": 512, "pattern": PLAIN_TEXT_PATTERN},
        },
        "verified": {"validation": "jsonschema", "schema": {"type": ["boolean", "null"]}},
        "verification_note": {
            "validation": "jsonschema",
            "schema": {"type": "string", "maxLength": 255, "pattern": PLAIN_TEXT_PATTERN},
        },
        "authenticated_source": {
            "validation": "jsonschema",
            "schema": {"type": "string", "maxLength": 512, "pattern": PLAIN_TEXT_PATTERN},
        },
        "authenticated_transport": {"validation": "jsonschema", "schema": {"type": "string", "enum": ["", *AUTHENTICATED_TRANSPORTS]}},
        "parse_status": {"validation": "jsonschema", "schema": {"type": ["string", "null"], "enum": [*PARSE_STATUSES, None]}},
        "parse_note": {
            "validation": "jsonschema",
            "schema": {"type": "string", "maxLength": 255, "pattern": PLAIN_TEXT_PATTERN},
        },
    }
    CREATE_REQUIRED: ClassVar[list[str]] = ["content_digest"]

    content_digest = models.CharField(
        max_length=64,
        blank=True,
        default="",
        db_index=True,
        help_text="SHA-256 of the document's exact bytes, lower-case hex. Identity and the idempotency key.",
    )
    format = models.CharField(
        max_length=32,
        blank=True,
        default="cyclonedx",
        help_text="The document format: cyclonedx (spdx is not read yet).",
    )
    spec_version = models.CharField(
        max_length=16,
        blank=True,
        default="",
        help_text="The format's version as the document states it (CycloneDX specVersion: 1.7).",
    )
    serial_number = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="The document's serialNumber (urn:uuid:...). With subject_digest, names the lineage.",
    )
    revision = models.PositiveIntegerField(
        default=1, help_text="The document's own version counter, from 1. A rescan of one image is the next revision."
    )
    subject_digest = models.CharField(
        max_length=160,
        blank=True,
        default="",
        help_text="The digest of the artifact described (an image digest sha256:...). Empty where the document names none.",
    )
    produced_at = models.DateTimeField(
        null=True, blank=True, default=None, help_text="The document's metadata.timestamp. Null = it states none."
    )
    generator = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="The first tool that produced it, as name@version (syft@1.51.0).",
    )
    component_count = models.PositiveIntegerField(default=0, help_text="How many components the document lists.")
    signer = models.CharField(
        max_length=512,
        blank=True,
        default="",
        help_text="The identity of the verified signer. Non-empty only when verified is true.",
    )
    verified = models.BooleanField(
        null=True,
        blank=True,
        default=None,
        help_text="True verified, False verification ran and failed, Null not checked. The caller decides; this records it.",
    )

    verification_note = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text=(
            "Why the document is not verified: for a refused one (verified false) the failing check "
            "(signer-identity, subject-digest, predicate-type); for one that could not be checked "
            "(verified null) the reason. Empty when verified is true."
        ),
    )

    authenticated_source = models.CharField(
        max_length=512,
        blank=True,
        default="",
        help_text=(
            "For an unsigned document its caller fetched itself from a system it authenticated to (over verified TLS, or "
            "plain http where the installation allows it; authenticated_transport says which): "
            "that system, in the caller's stable terms. Non-empty only when verified is null and signer and "
            "verification_note are empty. Such a document was parsed and is never verified or current. "
            "Source: the ingesting collector's source-authenticated outcome."
        ),
    )

    authenticated_transport = models.CharField(
        max_length=16,
        blank=True,
        default="",
        help_text=(
            "How a source-authenticated document's bytes travelled: tls-verified, or plaintext where the "
            "installation allows plain http (TAP_COMPUTING_CORE_SBOM_PLAINTEXT_SOURCES=allow). Set exactly when "
            "authenticated_source is; empty otherwise. Source: the ingesting collector's stated transport."
        ),
    )

    # Parsing is not authentication (req-computing-core-file-format-record): whether the body
    # parsed is recorded apart from verified, signer and verification_note, and neither changes
    # the other. An invalid parse does decide currency: current() skips it (-9).
    parse_status = models.CharField(  # noqa: DJ001  (req-computing-core-file-format-record-6)
        max_length=16,
        null=True,
        blank=True,
        default=None,
        help_text="What parsing found: valid, invalid, or null for not checked (never parsed).",
    )
    parse_note = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="The failed check when parse_status is invalid; empty otherwise.",
    )

    class Meta(BaseModel.Meta):
        db_table = "computing_core__sbom_document"

    def validate_produced_at(self) -> None:
        """``produced_at`` is null, a datetime, or an RFC 3339 string with a zone (a loaded row holds a datetime)."""
        value = self.produced_at
        if value is None or isinstance(value, datetime):
            return
        if not isinstance(value, str) or not re.fullmatch(TIMESTAMP_PATTERN, value):
            raise ValidationError({"produced_at": ["produced_at must be an RFC 3339 date-time with a time zone."]})

    @classmethod
    def from_db(cls, db: Any, field_names: Any, values: Any, **kwargs: Any) -> SbomDocument:
        """Load a row and remember its stored transport, so a change to ``plaintext`` is seen (source-auth-9)."""
        instance = super().from_db(db, field_names, values, **kwargs)
        instance._stored_transport = instance.__dict__.get("authenticated_transport")
        instance._stored_source = instance.__dict__.get("authenticated_source")
        return instance

    def validate(self) -> None:
        """``signer`` is non-empty only when ``verified`` is true (req-computing-core-sbom-document-3)."""
        if self.signer and self.verified is not True:
            raise ValidationError({"signer": ["signer may be set only when verified is true."]})
        if self.verified is True and not self.signer:
            raise ValidationError({"signer": ["a verified document names its signer."]})
        if self.verified is True and self.verification_note:
            raise ValidationError({"verification_note": ["a verified document has no verification note."]})
        if self.verified is False and not self.verification_note:
            raise ValidationError({"verification_note": ["a refused document names the check that failed."]})
        # req-computing-core-sbom-source-auth-3: a source names a system, and is recorded only for a document nobody verified or refused.
        if self.authenticated_source and not self.authenticated_source.strip():
            raise ValidationError({"authenticated_source": ["authenticated_source names the system the document was fetched from; whitespace is not a name."]})
        if self.authenticated_source and (self.verified is not None or self.signer or self.verification_note):
            raise ValidationError({"authenticated_source": ["authenticated_source may be set only when verified is null and signer and verification_note are empty."]})
        # req-computing-core-sbom-source-auth-8: the transport is stated exactly when a source is.
        if self.authenticated_source and self.authenticated_transport not in AUTHENTICATED_TRANSPORTS:
            raise ValidationError({"authenticated_transport": ["a source-authenticated document states its transport: tls-verified or plaintext."]})
        if not self.authenticated_source and self.authenticated_transport:
            raise ValidationError({"authenticated_transport": ["authenticated_transport is set only with authenticated_source."]})
        # req-computing-core-sbom-source-auth-9 holds on every write path, not only the parser's: a row that comes
        # to claim a plaintext source, by creation or by changing its transport, is refused where the installation
        # refuses plaintext sources. A row already recorded as plaintext while the installation allowed it is not
        # made unwritable by a later change of posture, but only while its claim (source and transport) is the one
        # it was recorded with; a new source on it is a new claim.
        unchanged_plaintext_claim = (
            not self._state.adding
            and getattr(self, "_stored_transport", None) == "plaintext"
            and getattr(self, "_stored_source", None) == self.authenticated_source
        )
        if self.authenticated_transport == "plaintext" and not unchanged_plaintext_claim:
            from tap_plugin.computing_core.sbom.verification import PLAINTEXT_SOURCES_ENV, plaintext_sources_allowed

            if not plaintext_sources_allowed():
                raise ValidationError({"authenticated_transport": [f"this installation refuses plaintext SBOM sources; {PLAINTEXT_SOURCES_ENV}=allow permits them."]})
        self._validate_parse_outcome()

    def _validate_parse_outcome(self) -> None:
        """The parse outcome is strict (req-computing-core-file-format-record-6).

        ``invalid`` names its failed check (whitespace is not a check) and ``valid`` names none. Only a verified or a
        source-authenticated document is ever parsed, so a refused or not-observable one is null.
        """
        if self.parse_status not in (None, *PARSE_STATUSES):
            raise ValidationError({"parse_status": ["parse_status is valid, invalid or null."]})
        if self.parse_status == "invalid" and not self.parse_note.strip():
            raise ValidationError({"parse_note": ["an invalid document names the check that failed."]})
        if self.parse_status != "invalid" and self.parse_note:
            raise ValidationError({"parse_note": ["parse_note is set only when parse_status is invalid."]})
        parsed_at_all = self.verified is True or bool(self.authenticated_source)
        if self.parse_status is not None and not parsed_at_all:
            raise ValidationError(
                {"parse_status": ["a refused or not-observable document is never parsed; its parse_status is null."]}
            )

    @classmethod
    def current(cls, subject_digest: str, serial_number: str) -> SbomDocument | None:
        """The current document of one lineage: the highest ``revision`` among VERIFIED documents.

        A document that was refused or could not be checked (``verified`` false or null) is kept
        on the grid but is never current: its contents were not trusted, so it cannot supersede one
        that was. Nor is a verified document whose body failed to parse (``parse_status``
        ``invalid``): a signed but unparseable SBOM inventories nothing, so it cannot supersede one
        that does (req-computing-core-file-format-record-9). ``valid`` and null (not checked) are
        both eligible, so rows recorded before the parse outcome existed keep their standing.
        ``None`` where the lineage has no such document.
        """
        return (
            cls.objects.filter(subject_digest=subject_digest, serial_number=serial_number, verified=True)
            .exclude(parse_status="invalid")
            .order_by("-revision", "content_digest")
            .first()
        )

    def get_name(self) -> str:
        return f"sbom {self.content_digest[:12]} r{self.revision}".strip()

    def __str__(self) -> str:
        return self.get_name()
