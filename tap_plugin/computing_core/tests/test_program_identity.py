"""A program is a running instance, keyed by what runs it (req-computing-core-program-identity).

The key is ``(runs_on, program_name, path, entry)``; ``runs_on`` is the canonical reference of the runner, built by
``computing_core.references``; a runner whose type declares no natural key is refused; the key is fixed once written;
no command line is stored. Ruled by George 2026-11-29 (regscale session Q148, Q151).
"""

import importlib
import json
import uuid

import pytest
import tap_plugin.computing_core.models as computing  # noqa: F401 — trigger model registration
from tap_plugin.computing_core.references import UnkeyableRunnerError, node_ref, reference_problem, runner_ref
from tap_plugin.computing_core.tests.conftest import RUNNER_HOST, create_node, program

from django.apps import apps
from django.db import migrations

from tap_grid.grift import grift_import
from tap_grid.grift.upgrade import build_header
from tap_grid.models import Entity
from tap_grid.registry import get_model_class
from tap_grid.models import BaseModel
from tap_grid.services import delete_node, patch_node

migration = importlib.import_module("tap_plugin.computing_core.migrations.0002_program_instance_key")

TYPE = "computing_core__program"
HOST_TYPE = "dimension:tap.computing.host_type"
WEB = node_ref("computing_core__host", RUNNER_HOST)
OTHER = node_ref("computing_core__host", {HOST_TYPE: "assert", "stable_id": "other-runner"})
PYTHON = "/usr/bin/python3.14"


def _errors(result) -> str:
    return " ".join(str(e) for e in result.errors)


def _create(payload: dict):
    result = create_node(TYPE, payload)
    assert result.success, f"create_node failed: {result.errors}"
    return get_model_class(TYPE).objects.get(entity=Entity.objects.get(pk=result.entity_id))


def _batch(**fields) -> dict:
    """A GRIFT document carrying one program, keyed by its natural key (no entity id)."""
    node = {
        "entity": {"ref": "p", "entity_type": TYPE, "name": fields["program_name"], "dimensions": {"tap.computing": "runtime"}},
        "node": {"name": "", "version": "", "path": "", "entry": "", **fields},
    }
    document: dict = {
        "_reserved": {},
        "batches": [
            {
                "batch_entity": {"entity_id": str(uuid.uuid4()), "entity_type": "batch", "name": "program test", "dimensions": {}},
                "batch_node": {"name": "program test", "description": "", "source": "test", "metadata": {}},
                "nodes": [node],
                "edges": [],
            }
        ],
    }
    document["metadata"] = build_header(document)
    return document


@pytest.mark.django_db
class TestKey:
    @pytest.mark.spec("req-computing-core-program-identity-1")
    def test_the_key_is_the_runner_name_path_and_entry(self):
        model = get_model_class(TYPE)
        assert model.NATURAL_KEY == ("runs_on", "program_name", "path", "entry")
        assert set(model.CREATE_REQUIRED) == {"runs_on", "program_name"}
        assert "version" not in model.NATURAL_KEY

    @pytest.mark.spec("req-computing-core-program-identity-1")
    @pytest.mark.parametrize("payload", [{"program_name": "gunicorn"}, {"runs_on": WEB}, {"runs_on": WEB, "program_name": ""}])
    def test_a_runner_and_a_name_are_required(self, payload):
        assert not create_node(TYPE, payload).success

    @pytest.mark.spec("req-computing-core-program-identity-1")
    def test_one_program_in_two_runners_is_two_programs(self):
        model = get_model_class(TYPE)
        a = _create(program("gunicorn", path=PYTHON, entry="-m gunicorn"))
        b = _create(program("gunicorn", path=PYTHON, entry="-m gunicorn", runs_on=OTHER))
        assert a.pk != b.pk
        assert model.find_existing(runs_on=WEB, program_name="gunicorn", path=PYTHON, entry="-m gunicorn").pk == a.pk
        assert model.find_existing(runs_on=OTHER, program_name="gunicorn", path=PYTHON, entry="-m gunicorn").pk == b.pk

    @pytest.mark.spec("req-computing-core-program-identity-1")
    def test_a_new_version_is_the_same_instance(self):
        model = get_model_class(TYPE)
        key = {"runs_on": WEB, "program_name": "gunicorn", "path": PYTHON, "entry": "-m gunicorn"}
        assert grift_import(_batch(**key, version="23.0.0")).success
        result = grift_import(_batch(**key, version="23.1.0"))
        assert result.success, [e.message for e in result.errors[:5]]
        rows = list(model.objects.filter(program_name="gunicorn"))
        assert len(rows) == 1
        assert rows[0].version == "23.1.0"

    @pytest.mark.spec("req-computing-core-program-identity-4")
    def test_an_interpreter_entry_is_identity(self):
        manage = _create(program("tap-web", path=PYTHON, entry="/app/manage.py"))
        gunicorn = _create(program("gunicorn", path=PYTHON, entry="-m gunicorn"))
        bare = _create(program("sshd", path="/usr/sbin/sshd"))
        assert len({manage.pk, gunicorn.pk, bare.pk}) == 3
        assert bare.entry == ""
        assert (gunicorn.path, gunicorn.entry, gunicorn.program_name) == (PYTHON, "-m gunicorn", "gunicorn")

    @pytest.mark.spec("req-computing-core-program-identity-4")
    @pytest.mark.parametrize(
        "entry",
        ["", "/app/manage.py", "manage.py", "bin/run-x.sh", "~/app/run_v2+x.py", "-m gunicorn", "-m tap.wsgi", "-m http.server"],
    )
    def test_an_entry_is_a_path_or_a_module(self, entry):
        assert _create(program("app", path=PYTHON, entry=entry)).entry == entry

    @pytest.mark.spec("req-computing-core-program-identity-4")
    @pytest.mark.parametrize(
        "entry",
        [
            "python app.py --password x",
            "app.py --password x",
            "/app/manage.py runserver",
            "-m gunicorn --bind 0.0.0.0:8000",
            "--password=x",
            "-c print(1)",
            "-m",
            "-m 9lives",
            "-m gunicorn.",
            "-mgunicorn",
            " /app/manage.py",
            "/app/manage.py\n",
            "/app/x\x00y",
            "password=secret",
            "token=abc",
            "https://user:secret@example/db",
            "/app/run.py?token=abc",
            "/app/a&b",
            "/app/%41",
            "user@host",
            "C:/app/run.py",
            "/opt/app/run-ä.py",
        ],
    )
    def test_arguments_and_flags_are_refused(self, entry):
        result = create_node(TYPE, program("app", path=PYTHON, entry=entry))
        assert not result.success
        assert "never holds arguments" in _errors(result)

    @pytest.mark.spec("req-computing-core-program-identity-4")
    def test_a_patch_cannot_slip_arguments_into_entry_either(self):
        node = _create(program("app", path=PYTHON))
        result = patch_node(node.entity_id, {"entry": "app.py --token abc"})
        assert not result.success

    @pytest.mark.spec("req-computing-core-program-identity-5")
    def test_the_whole_record_hook_extends_the_base_hook(self, monkeypatch):
        def base_refuses(self):
            from django.core.exceptions import ValidationError

            raise ValidationError({"__all__": ["base hook ran"]})

        monkeypatch.setattr(BaseModel, "validate", base_refuses)
        result = create_node(TYPE, program("gunicorn"))
        assert not result.success
        assert "base hook ran" in _errors(result)

    @pytest.mark.spec("req-computing-core-program-identity-5")
    def test_base_field_validation_still_applies(self):
        result = create_node(TYPE, program("gunicorn", version=7))
        assert not result.success

    @pytest.mark.spec("req-computing-core-program-identity-4")
    def test_no_command_line_field(self):
        model = get_model_class(TYPE)
        fields = {f.name for f in model._meta.get_fields()}
        for name in ("argv", "args", "arguments", "command", "command_line", "cmdline"):
            assert name not in fields
            assert name not in model.FIELD_CRUD_SCHEMA
        assert set(model.FIELD_CRUD_SCHEMA) == {"runs_on", "name", "program_name", "version", "path", "entry"}
        assert not create_node(TYPE, program("gunicorn", command_line="gunicorn --bind 0.0.0.0:8000")).success

    @pytest.mark.spec("req-computing-core-program-identity-5")
    @pytest.mark.parametrize(
        ("field", "value"),
        [("runs_on", OTHER), ("program_name", "uvicorn"), ("path", "/usr/local/bin/python3"), ("entry", "-m uvicorn")],
    )
    def test_the_key_is_fixed_once_written(self, field, value):
        node = _create(program("gunicorn", path=PYTHON, entry="-m gunicorn"))
        result = patch_node(node.entity_id, {field: value})
        assert not result.success
        assert "fixed once written" in _errors(result)
        node.refresh_from_db()
        assert (node.runs_on, node.program_name, node.path, node.entry) == (WEB, "gunicorn", PYTHON, "-m gunicorn")

    @pytest.mark.spec("req-computing-core-program-identity-5")
    def test_name_and_version_may_change(self):
        node = _create(program("gunicorn", path=PYTHON, entry="-m gunicorn", version="23.0.0"))
        result = patch_node(node.entity_id, {"name": "web server", "version": "23.1.0"})
        assert result.success, result.errors
        node.refresh_from_db()
        assert (node.name, node.version) == ("web server", "23.1.0")


@pytest.mark.django_db
class TestReference:
    @pytest.mark.spec("req-computing-core-program-identity-2")
    def test_the_canonical_form(self):
        ref = node_ref("aws_core__aws_ecs_container", {"container_arn": "arn:aws:ecs:us-east-1:1:container/c/t/é"})
        assert ref == '{"key":{"container_arn":"arn:aws:ecs:us-east-1:1:container/c/t/é"},"type":"aws_core__aws_ecs_container"}'
        assert ref == json.dumps(json.loads(ref), sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    @pytest.mark.spec("req-computing-core-program-identity-2")
    def test_a_dimension_entry_is_named_by_its_entry(self):
        ref = runner_ref("computing_core__host", RUNNER_HOST)
        assert ref == WEB
        assert json.loads(ref)["key"] == {"dimension:tap.computing.host_type": "assert", "stable_id": "test-runner"}

    @pytest.mark.spec("req-computing-core-program-identity-2")
    def test_a_program_may_run_a_program(self):
        gunicorn = _create(program("gunicorn", path=PYTHON, entry="-m gunicorn"))
        outer = runner_ref(
            TYPE,
            {f: getattr(gunicorn, f) for f in ("runs_on", "program_name", "path", "entry")},
        )
        web = _create({"runs_on": outer, "program_name": "tap-web", "entry": "tap.wsgi"})
        assert json.loads(json.loads(web.runs_on)["key"]["runs_on"]) == json.loads(WEB)

    @pytest.mark.spec("req-computing-core-program-identity-2")
    @pytest.mark.parametrize(
        "runs_on",
        [
            "not json",
            "[]",
            '{"type":"computing_core__host"}',
            '{"type":"computing_core__host","key":{"stable_id":"x"}}',  # an entry missing
            '{"type":"computing_core__host","key":{"dimension:tap.computing.host_type":"assert","stable_id":"x","name":"y"}}',
            '{"type":"computing_core__host","key":{"dimension:tap.computing.host_type":"assert","stable_id":null}}',
            '{"type": "computing_core__host", "key": {"dimension:tap.computing.host_type": "assert", "stable_id": "x"}}',
            '{"type":"computing_core__host","key":{"stable_id":"x","dimension:tap.computing.host_type":"assert"}}',
        ],
    )
    def test_a_bad_or_non_canonical_reference_is_refused(self, runs_on):
        assert reference_problem(runs_on) is not None
        assert not create_node(TYPE, {"runs_on": runs_on, "program_name": "gunicorn"}).success

    @pytest.mark.spec("req-computing-core-program-identity-3")
    @pytest.mark.parametrize(
        "entity_type",
        ["computing_core__application_flow", "computing_core__tcp_connection", "nobody__not_a_type"],
    )
    def test_an_unkeyable_runner_is_refused(self, entity_type):
        with pytest.raises(UnkeyableRunnerError, match=entity_type):
            runner_ref(entity_type, {"entity_id": str(uuid.uuid4())})
        result = create_node(TYPE, {"runs_on": node_ref(entity_type, {"entity_id": "x"}), "program_name": "gunicorn"})
        assert not result.success
        assert entity_type in _errors(result)


@pytest.mark.django_db
class TestMigration:
    """0002 refuses a database holding programs (req-computing-core-program-identity-6).

    The test database is built from the models, so the migration's first ``RunPython`` is called directly, with the
    live app registry standing in for the migration's historical one (it reads only the table's row count).
    """

    @pytest.mark.spec("req-computing-core-program-identity-6")
    def test_a_database_with_a_program_is_refused_with_the_reload_instruction(self):
        _create(program("gunicorn"))
        with pytest.raises(migration.StoredProgramsPresent, match=r"Reload the grid") as refused:
            migration.refuse_stored_programs(apps, None)
        assert "1 computing_core__program row" in str(refused.value)

    @pytest.mark.spec("req-computing-core-program-identity-6")
    def test_a_tombstoned_program_is_refused_too(self):
        node = _create(program("gunicorn"))
        assert delete_node(node.entity_id).success
        assert Entity.objects.get(pk=node.entity_id).deleted_at is not None
        with pytest.raises(migration.StoredProgramsPresent):
            migration.refuse_stored_programs(apps, None)

    @pytest.mark.spec("req-computing-core-program-identity-6")
    def test_an_empty_table_passes_and_changes_nothing(self):
        _create_host = create_node(
            "computing_core__host", {"host_type": "assert", "stable_id": "not-a-program", "kind": "container"}
        )
        assert _create_host.success
        before = Entity.objects.count()
        migration.refuse_stored_programs(apps, None)
        assert Entity.objects.count() == before

    def test_the_refusal_runs_before_any_schema_change(self):
        first = migration.Migration.operations[0]
        assert isinstance(first, migrations.RunPython) and first.code is migration.refuse_stored_programs
        assert first.reverse_code is migrations.RunPython.noop

    @pytest.mark.spec("req-computing-core-program-identity-6")
    def test_a_rollback_over_a_program_is_refused_with_the_reload_instruction(self):
        _create(program("gunicorn"))
        with pytest.raises(migration.StoredProgramsPresent, match=r"refuses to roll back") as refused:
            migration.refuse_rollback_over_programs(apps, None)
        assert "Reload the grid" in str(refused.value)

    @pytest.mark.spec("req-computing-core-program-identity-6")
    def test_a_rollback_over_an_empty_table_passes(self):
        migration.refuse_rollback_over_programs(apps, None)

    def test_the_rollback_refusal_runs_before_any_column_is_dropped(self):
        operations = migration.Migration.operations
        last = operations[-1]
        assert isinstance(last, migrations.RunPython) and last.code is migrations.RunPython.noop
        assert last.reverse_code is migration.refuse_rollback_over_programs
        assert [op for op in operations if isinstance(op, migrations.RunPython)] == [operations[0], last], (
            "no other data step: the migration writes and deletes nothing"
        )
