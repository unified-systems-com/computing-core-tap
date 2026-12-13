"""TAP Computing Core plugin AppConfig."""

from tap_plugins.base import TapPluginConfig

#: Slug -> why it was removed. Recorded with core's retired-type registry in ready(), so a seed
#: from an older plugin pin that still carries one of these nodes is stripped at the seeding
#: boundary with this reason instead of failing the boot (tap_grid/grift/retired.py).
RETIRED_ENTITY_TYPES: dict[str, str] = {
    "computing_core__user": (
        "removed 2026-10-08 (computing-core#27): a person is identity_core__human, "
        "and an account on a host is computing_core__os_user; re-publish the bundle with the "
        "node as identity_core__human (or os_user, if it was an account) and drop the user node"
    ),
}


def check_plaintext_sources_setting() -> None:
    """Read the plaintext-sources switch once at startup, so a bad value stops the process instead of reading as
    either answer at the first document (req-computing-core-sbom-source-auth-9)."""
    from django.core.exceptions import ImproperlyConfigured
    from tap_plugin.computing_core.sbom.verification import PlaintextSettingError, plaintext_sources_allowed

    try:
        plaintext_sources_allowed()
    except PlaintextSettingError as exc:
        raise ImproperlyConfigured(str(exc)) from exc


class ComputingCoreConfig(TapPluginConfig):
    def ready(self) -> None:
        super().ready()
        from tap_grid.registry import retire_entity_type

        for slug, reason in RETIRED_ENTITY_TYPES.items():
            retire_entity_type(slug, reason)
        check_plaintext_sources_setting()
