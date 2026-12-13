"""A source-authenticated SBOM states its transport, and plain http is the installation's call (req-computing-core-sbom-source-auth-8, -9).

George, Q97 (2026-12-13): "make tls an optional setting in the computing_core plugin that can be called with a
variable". The variable is ``TAP_COMPUTING_CORE_SBOM_PLAINTEXT_SOURCES`` (``refuse`` or ``allow``); unset is
``refuse``, the rule before it existed.
"""

import uuid
from pathlib import Path

import pytest
import tap_plugin.computing_core.models as computing  # noqa: F401 — trigger model registration
from tap_plugin.computing_core.sbom import Verification, parse_cyclonedx, record_document
from tap_plugin.computing_core.sbom.verification import (
    PLAINTEXT_SOURCES_ENV,
    PlaintextSettingError,
    plaintext_sources_allowed,
)

from tap_grid.services import create_node

CORPUS = Path(__file__).resolve().parent / "corpus" / "tap-web-latest-arm64.cdx.json"
HOST = str(uuid.UUID("01a13c38-4f5e-735c-9cf2-1f159f4282b6"))
TYPE = "computing_core__sbom_document"
SOURCE = '["anchore-test","acct"]'
OVER_TLS = Verification("source-authenticated", source=SOURCE, transport="tls-verified")
OVER_HTTP = Verification("source-authenticated", source=SOURCE, transport="plaintext")


@pytest.fixture(scope="module")
def corpus_bytes() -> bytes:
    return CORPUS.read_bytes()


@pytest.fixture
def setting(monkeypatch):
    def set_to(value: str | None) -> None:
        if value is None:
            monkeypatch.delenv(PLAINTEXT_SOURCES_ENV, raising=False)
        else:
            monkeypatch.setenv(PLAINTEXT_SOURCES_ENV, value)

    return set_to


def document(batch) -> dict:
    (row,) = batch.nodes_of(TYPE)
    return row.properties


class TestTheTransportIsStated:
    @pytest.mark.spec("req-computing-core-sbom-source-auth-8")
    @pytest.mark.parametrize("transport", ["", "https", "TLS-VERIFIED"])
    def test_a_source_authenticated_outcome_states_a_known_transport(self, transport):
        with pytest.raises(ValueError, match="states its transport"):
            Verification("source-authenticated", source=SOURCE, transport=transport)

    @pytest.mark.spec("req-computing-core-sbom-source-auth-8")
    @pytest.mark.parametrize(
        "outcome, fields",
        [("verified", {"signer": "ci"}), ("refused", {"check": "subject-digest"}), ("not-observable", {})],
    )
    def test_no_other_outcome_takes_a_transport(self, outcome, fields):
        with pytest.raises(ValueError, match="only a source-authenticated document records a transport"):
            Verification(outcome, transport="tls-verified", **fields)


class TestTheSwitch:
    @pytest.mark.spec("req-computing-core-sbom-source-auth-9")
    @pytest.mark.parametrize(("value", "allowed"), [(None, False), ("refuse", False), ("allow", True)])
    def test_unset_is_refuse(self, setting, value, allowed):
        setting(value)
        assert plaintext_sources_allowed() is allowed

    @pytest.mark.spec("req-computing-core-sbom-source-auth-9")
    @pytest.mark.parametrize("value", ["", "yes", "Allow", "true", "1"])
    def test_any_other_value_is_an_error_not_an_answer(self, setting, value):
        setting(value)
        with pytest.raises(PlaintextSettingError):
            plaintext_sources_allowed()

    @pytest.mark.spec("req-computing-core-sbom-source-auth-9")
    def test_a_bad_value_stops_startup(self, setting):
        from django.core.exceptions import ImproperlyConfigured
        from tap_plugin.computing_core.apps import ComputingCoreConfig, check_plaintext_sources_setting

        setting("sometimes")
        with pytest.raises(ImproperlyConfigured, match=PLAINTEXT_SOURCES_ENV):
            check_plaintext_sources_setting()
        assert "check_plaintext_sources_setting()" in __import__("inspect").getsource(ComputingCoreConfig.ready)


class TestPlaintextIsTheInstallationsCall:
    @pytest.mark.spec("req-computing-core-sbom-source-auth-9")
    @pytest.mark.parametrize("value", [None, "refuse"])
    def test_refused_unless_allowed_for_parse_and_for_record(self, setting, corpus_bytes, value):
        setting(value)
        with pytest.raises(ValueError, match=f"{PLAINTEXT_SOURCES_ENV}=allow"):
            parse_cyclonedx(corpus_bytes, host_id=HOST, verification=OVER_HTTP)
        with pytest.raises(ValueError, match=f"{PLAINTEXT_SOURCES_ENV}=allow"):
            record_document(corpus_bytes, verification=OVER_HTTP)

    @pytest.mark.spec("req-computing-core-sbom-source-auth-9")
    def test_allowed_it_is_parsed_and_the_document_and_report_say_plaintext(self, setting, corpus_bytes):
        setting("allow")
        batch = parse_cyclonedx(corpus_bytes, host_id=HOST, verification=OVER_HTTP)
        row = document(batch)
        assert (row["verified"], row["authenticated_source"], row["authenticated_transport"]) == (
            None,
            SOURCE,
            "plaintext",
        )
        assert batch.report.authenticated_transport == "plaintext"

    @pytest.mark.spec("req-computing-core-sbom-source-auth-8")
    def test_over_tls_it_is_parsed_whatever_the_switch(self, setting, corpus_bytes):
        setting("refuse")
        batch = parse_cyclonedx(corpus_bytes, host_id=HOST, verification=OVER_TLS)
        assert document(batch)["authenticated_transport"] == "tls-verified"
        assert batch.report.authenticated_transport == "tls-verified"


@pytest.mark.django_db
class TestTheRow:
    @pytest.mark.spec("req-computing-core-sbom-source-auth-8")
    def test_a_source_needs_a_transport_and_a_transport_needs_a_source(self, setting):
        setting("allow")
        base = {"content_digest": "cd" * 32}
        assert not create_node(TYPE, {**base, "authenticated_source": SOURCE}).success
        assert not create_node(
            TYPE, {**base, "content_digest": "ce" * 32, "authenticated_transport": "plaintext"}
        ).success
        assert create_node(
            TYPE,
            {
                **base,
                "content_digest": "cf" * 32,
                "authenticated_source": SOURCE,
                "authenticated_transport": "plaintext",
            },
        ).success

    @pytest.mark.spec("req-computing-core-sbom-source-auth-9")
    @pytest.mark.parametrize("value", [None, "refuse"])
    def test_no_write_path_creates_a_plaintext_row_where_it_is_refused(self, setting, value):
        """computing-core-tap#145 review (Codex): the switch holds for the generic node service too."""
        setting(value)
        row = {"content_digest": "d0" * 32, "authenticated_source": SOURCE, "authenticated_transport": "plaintext"}
        result = create_node(TYPE, row)
        assert not result.success and "TAP_COMPUTING_CORE_SBOM_PLAINTEXT_SOURCES" in str(result.errors)
        assert create_node(TYPE, {**row, "authenticated_transport": "tls-verified"}).success

    @pytest.mark.spec("req-computing-core-sbom-source-auth-9")
    def test_no_row_is_changed_to_plaintext_where_it_is_refused(self, setting):
        """computing-core-tap#145 review round 2 (Codex, Grok): an update is a write path too."""
        from tap_grid.services import patch_node

        setting("refuse")
        created = create_node(
            TYPE,
            {"content_digest": "d1" * 32, "authenticated_source": SOURCE, "authenticated_transport": "tls-verified"},
        )
        assert created.success
        result = patch_node(created.entity_id, {"authenticated_transport": "plaintext"})
        assert not result.success and "TAP_COMPUTING_CORE_SBOM_PLAINTEXT_SOURCES" in str(result.errors)

    @pytest.mark.spec("req-computing-core-sbom-source-auth-9")
    @pytest.mark.parametrize(
        "change",
        [
            {"generator": "syft 1.18.1"},
            {"authenticated_source": '["another-scanner","acct"]'},
            {"content_digest": "e1" * 32},
            {"subject_digest": "sha256:" + "e2" * 32},
            {"revision": 7},
            {"authenticated_transport": "tls-verified"},
        ],
    )
    def test_a_row_stored_as_plaintext_is_read_only_where_plaintext_is_refused(self, setting, change):
        """George, Q100a (2026-12-13): no write to a stored plaintext row is accepted under refuse, whatever it
        changes; computing-core-tap#145 review round 4 (Codex) found that content could otherwise be swapped."""
        from tap_grid.services import patch_node

        setting("allow")
        created = create_node(
            TYPE, {"content_digest": "d2" * 32, "authenticated_source": SOURCE, "authenticated_transport": "plaintext"}
        )
        assert created.success
        setting("refuse")
        result = patch_node(created.entity_id, change)
        assert not result.success and "read-only" in str(result.errors) and PLAINTEXT_SOURCES_ENV in str(result.errors)
        setting("allow")
        assert patch_node(created.entity_id, change).success
