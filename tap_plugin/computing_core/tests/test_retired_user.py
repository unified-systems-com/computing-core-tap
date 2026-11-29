"""`computing_core__user` stays retired (computing-core#27).

A person is `identity_core__human`; an account on a host is `os_user`. These check the manifest
no longer defines `user`, core's retired-type registry knows why, an older seed that still
carries a `user` node is stripped rather than failed. (Migration 0007, which deleted the rows a grid
upgraded in place held, went with the TAP 0.6.0 migration reset.)
"""

import tomllib
from pathlib import Path

import pytest
import tap_plugin.computing_core.models as computing  # noqa: F401 — trigger model registration

from tap_grid.grift.retired import strip_retired_types
from tap_grid.registry import get_model_class, retired_entity_reason

RETIRED = "computing_core__user"
_PLUGIN_DIR = Path(__file__).resolve().parents[1]


def test_the_manifest_no_longer_defines_user():
    models = tomllib.loads((_PLUGIN_DIR / "tap-plugin.toml").read_text())["models"]
    assert RETIRED not in models
    assert "computing_core__os_user" in models, "positive control: the manifest's models were read"
    assert not (_PLUGIN_DIR / "models" / "user.py").exists()


def test_core_records_the_retirement_and_its_reason():
    reason = retired_entity_reason(RETIRED)
    assert reason and "identity_core__human" in reason
    with pytest.raises(LookupError):
        get_model_class(RETIRED)


@pytest.mark.django_db
def test_an_older_seed_carrying_user_is_stripped_not_failed():
    user_id = "019e73fe-33af-72c4-b998-1b6bc5ec7e91"
    doc = {
        "metadata": {"grift_version": "0"},
        "batches": [
            {
                "batch_entity": {"entity_id": "019e73fe-33ae-7375-ba2e-17710feab3e5", "entity_type": "batch"},
                "nodes": [
                    {"entity": {"entity_id": user_id, "entity_type": RETIRED, "name": "Sam"}, "node": {"name": "Sam"}},
                ],
                "edges": [],
            }
        ],
    }
    stripped_doc, report = strip_retired_types(doc)
    assert report.nodes == ((RETIRED, user_id),)
    assert stripped_doc["batches"][0]["nodes"] == []
