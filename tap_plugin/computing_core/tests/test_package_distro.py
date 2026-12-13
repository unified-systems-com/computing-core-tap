"""A package's key carries its distribution, and a language package's name its namespace (req-computing-core-package-9, -10, -11).

George ruled the key change on 2026-12-13 (Q95: one distro value in the key; language ecosystems take an explicit
``none``; the release is a property) and the namespace rule (Q96).
"""

import json

import pytest
import tap_plugin.computing_core.models  # noqa: F401 — trigger model registration
from tap_plugin.computing_core import package_identity as identity
from tap_plugin.computing_core.sbom import parse_cyclonedx, parse_cyclonedx_vulnerabilities
from tap_plugin.computing_core.tests.test_sbom_parse import HOST, PACKAGE, VERIFIED, _doc, _lib

from tap_grid.registry import get_model_class
from tap_grid.services import create_node, patch_node

DEB = {"ecosystem": "deb", "distro": "debian", "name": "openssl", "version": "3.0.11-1"}


def _packages(components: list[dict]) -> list[tuple[str, str, str, str]]:
    batch = parse_cyclonedx(_doc(components), host_id=HOST, verification=VERIFIED)
    return sorted(
        tuple(n.properties[f] for f in ("ecosystem", "distro", "name", "version")) for n in batch.nodes_of(PACKAGE)
    )


@pytest.mark.django_db
class TestKey:
    @pytest.mark.spec("req-computing-core-package-9")
    def test_the_key_is_ecosystem_distro_name_and_version(self):
        assert get_model_class(PACKAGE).NATURAL_KEY == ("ecosystem", "distro", "name", "version")

    @pytest.mark.spec("req-computing-core-package-9")
    def test_one_name_and_version_on_two_distributions_is_two_nodes(self):
        assert create_node(PACKAGE, DEB).success
        assert create_node(PACKAGE, {**DEB, "distro": "ubuntu"}).success
        model = get_model_class(PACKAGE)
        assert model.objects.filter(name="openssl").count() == 2
        assert model.find_existing(**DEB) is not None

    @pytest.mark.spec("req-computing-core-package-9")
    def test_distro_is_required_and_never_empty(self):
        assert not create_node(PACKAGE, {k: v for k, v in DEB.items() if k != "distro"}).success
        assert not create_node(PACKAGE, {**DEB, "distro": ""}).success

    @pytest.mark.spec("req-computing-core-package-9")
    @pytest.mark.parametrize(
        ("ecosystem", "distro", "ok"),
        [
            ("deb", "debian", True),
            ("rpm", "amzn", True),
            ("apk", "alpine", True),
            ("alpm", "arch", True),
            ("rpm", "opensuse-leap", True),
            ("deb", "none", False),
            ("deb", "Debian", False),
            ("deb", "debian 12", False),
            ("pypi", "none", True),
            ("npm", "none", True),
            ("pypi", "debian", False),
            ("generic", "none", True),
        ],
    )
    def test_distro_fits_the_ecosystem(self, ecosystem, distro, ok):
        assert (
            create_node(PACKAGE, {"ecosystem": ecosystem, "distro": distro, "name": "x", "version": "1"}).success is ok
        )

    @pytest.mark.spec("req-computing-core-package-9")
    def test_an_unlisted_distribution_is_accepted(self):
        """Open vocabulary: computing_core refuses no distribution it has not heard of."""
        assert create_node(PACKAGE, {**DEB, "distro": "someday-linux"}).success

    @pytest.mark.spec("req-computing-core-package-11")
    def test_the_release_is_not_identity_and_may_be_absent(self):
        result = create_node(PACKAGE, DEB)
        assert result.success
        node = get_model_class(PACKAGE).objects.get(entity_id=result.entity_id)
        assert node.distro_release is None
        assert patch_node(result.entity_id, {"distro_release": "debian-12"}).success
        assert get_model_class(PACKAGE).find_existing(**DEB).pk == node.pk

    def test_a_distribution_package_is_labelled_with_its_distribution(self):
        result = create_node(PACKAGE, DEB)
        node = get_model_class(PACKAGE).objects.get(entity_id=result.entity_id)
        node.entity.refresh_from_db()
        assert node.entity.name == "openssl 3.0.11-1 (debian)"
        result = create_node(PACKAGE, {"ecosystem": "pypi", "distro": "none", "name": "requests", "version": "2.32.3"})
        assert get_model_class(PACKAGE).objects.get(entity_id=result.entity_id).get_name() == "requests 2.32.3"


class TestParser:
    @pytest.mark.spec("req-computing-core-package-10")
    def test_the_distribution_is_the_purl_namespace_lower_cased(self):
        components = [
            _lib("curl", "8", ref="a", purl="pkg:deb/debian/curl@8?arch=amd64&distro=debian-12"),
            _lib("curl", "8", ref="b", purl="pkg:deb/Ubuntu/curl@8?arch=amd64&distro=ubuntu-24.04"),
        ]
        assert _packages(components) == [("deb", "debian", "curl", "8"), ("deb", "ubuntu", "curl", "8")]

    @pytest.mark.spec("req-computing-core-package-10")
    def test_the_release_is_the_distro_qualifier(self):
        batch = parse_cyclonedx(
            _doc([_lib("curl", "8", purl="pkg:deb/debian/curl@8?distro=debian-12")]),
            host_id=HOST,
            verification=VERIFIED,
        )
        assert batch.nodes_of(PACKAGE)[0].properties["distro_release"] == "debian-12"
        batch = parse_cyclonedx(
            _doc([_lib("curl", "8", purl="pkg:deb/debian/curl@8")]), host_id=HOST, verification=VERIFIED
        )
        assert batch.nodes_of(PACKAGE)[0].properties["distro_release"] is None

    @pytest.mark.spec("req-computing-core-package-10")
    @pytest.mark.parametrize(
        ("purl", "component_name", "name"),
        [
            ("pkg:maven/org.example/foo@1.2", "foo", "org.example/foo"),
            ("pkg:npm/%40scope/widget@3.0.0", "@scope/widget", "@scope/widget"),
            ("pkg:npm/@scope/widget@3.0.0", "@scope/widget", "@scope/widget"),
            ("pkg:golang/github.com/acme/tool@v1.4.0", "github.com/acme/tool", "github.com/acme/tool"),
            ("pkg:pypi/requests@2.32.3", "requests", "requests"),
        ],
    )
    def test_a_language_package_is_none_and_its_name_carries_its_namespace(self, purl, component_name, name):
        version = purl.rsplit("@", 1)[1]
        assert _packages([_lib(component_name, version, purl=purl)]) == [
            (purl.split("/")[0][4:], "none", name, version)
        ]

    @pytest.mark.spec("req-computing-core-package-10")
    def test_no_namespace_takes_the_document_s_one_operating_system(self):
        os_component = {
            "type": "operating-system",
            "bom-ref": "os",
            "name": "alpine",
            "version": "3.20",
            "properties": [{"name": "syft:distro:id", "value": "alpine"}],
        }
        assert _packages([_lib("zlib", "1.3", purl="pkg:apk/zlib@1.3"), os_component]) == [
            ("apk", "alpine", "zlib", "1.3")
        ]

    @pytest.mark.spec("req-computing-core-package-10")
    def test_no_namespace_and_no_one_distribution_is_skipped_and_says_why(self):
        batch = parse_cyclonedx(
            _doc(
                [_lib("zlib", "1.3", purl="pkg:apk/zlib@1.3"), _lib("curl", "8", ref="c", purl="pkg:deb/debian/curl@8")]
            ),
            host_id=HOST,
            verification=VERIFIED,
        )
        assert [n.properties["name"] for n in batch.nodes_of(PACKAGE)] == ["curl"]
        assert any("package identity" in reason for reason in batch.report.skipped_components)

    @pytest.mark.spec("req-computing-core-package-10")
    def test_a_distribution_namespace_of_two_segments_is_refused_not_collapsed(self):
        """computing-core-tap#142 review (Codex): vendor-a and vendor-b must not both become (deb, debian, curl, 8)."""
        components = [
            _lib("curl", "8", ref="a", purl="pkg:deb/debian/vendor-a/curl@8"),
            _lib("curl", "8", ref="b", purl="pkg:deb/debian/vendor-b/curl@8"),
            _lib("wget", "1", ref="c", purl="pkg:deb/debian/wget@1"),
        ]
        batch = parse_cyclonedx(_doc(components), host_id=HOST, verification=VERIFIED)
        assert [n.properties["name"] for n in batch.nodes_of(PACKAGE)] == ["wget"]
        assert (
            batch.report.skipped_components["package identity: a deb purl whose namespace has more than one segment"]
            == 2
        )

    @pytest.mark.spec("req-computing-core-package-10")
    def test_two_operating_systems_state_no_one_distribution(self):
        systems = [
            {"type": "operating-system", "bom-ref": f"os{i}", "name": name, "version": "1"}
            for i, name in enumerate(("alpine", "wolfi"))
        ]
        assert _packages([_lib("zlib", "1.3", purl="pkg:apk/zlib@1.3"), *systems]) == []

    @pytest.mark.spec("req-computing-core-package-10")
    def test_the_vulnerability_reader_keys_a_package_the_same_way(self):
        os_component = {"type": "operating-system", "bom-ref": "os", "name": "alpine", "version": "3.20"}
        document = json.loads(_doc([_lib("zlib", "1.3", ref="z", purl="pkg:apk/zlib@1.3"), os_component]))
        document["vulnerabilities"] = [{"id": "CVE-2026-0001", "affects": [{"ref": "z"}]}]
        batch = parse_cyclonedx_vulnerabilities(json.dumps(document).encode(), verification=VERIFIED)
        (match,) = batch.matches
        assert match.component.key == {"ecosystem": "apk", "distro": "alpine", "name": "zlib", "version": "1.3"}


class TestRules:
    """The pure rules, as every writer applies them."""

    def test_the_distribution_package_types(self):
        assert identity.DISTRO_PURL_TYPES == {"alpm", "apk", "deb", "rpm"}

    def test_a_purl_with_no_scheme_states_nothing(self):
        assert identity.from_purl("deb/debian/curl@8", "deb", "curl").problem


class TestSourcePackageDistro:
    """George, Q99 (2026-12-13): a source package is keyed by the distribution that built it, like its binaries."""

    @pytest.mark.spec("req-computing-core-source-package-5")
    def test_a_source_package_takes_its_binary_s_distribution(self):
        components = [
            _lib("libssl3", "3.0.11-1", ref="a", purl="pkg:apk/wolfi/libssl3@3.0.11-1?upstream=openssl"),
            _lib("libssl3", "3.0.11-1", ref="b", purl="pkg:apk/alpine/libssl3@3.0.11-1?upstream=openssl"),
        ]
        batch = parse_cyclonedx(_doc(components), host_id=HOST, verification=VERIFIED)
        sources = sorted(
            (n.properties["distro"], n.properties["name"]) for n in batch.nodes_of("computing_core__source_package")
        )
        assert sources == [("alpine", "openssl"), ("wolfi", "openssl")]

    @pytest.mark.spec("req-computing-core-source-package-5")
    def test_the_key_is_ecosystem_distro_name_and_version(self):
        assert get_model_class("computing_core__source_package").NATURAL_KEY == (
            "ecosystem",
            "distro",
            "name",
            "version",
        )
