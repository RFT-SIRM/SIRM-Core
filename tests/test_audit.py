# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from sirm_core.audit import AuditStore, AuditStoreError, GENESIS_HASH
from sirm_core.runtime import SIRMRuntime
from sirm_core.server import dispatch_get, dispatch_post


def _digest(value):
    encoded = json.dumps(
        value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _append(store, number, *, payload=None):
    request = {"task": number}
    return store.append(
        run_id=f"run-{number}",
        operation="test",
        outcome="EXACT_COMPUTATION",
        request_sha256=_digest(request),
        response={"value": number},
        trace=[{"sequence": 1, "stage": "test", "status": "PASS"}],
        engine={"name": "test-engine", "version": "1"},
        evidence_label="EXACT_COMPUTATION",
        request_payload=request if payload is None else payload,
    )


def test_ledger_appends_and_verifies_hash_chain(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    first = _append(store, 1)
    second = _append(store, 2)

    report = store.verify()

    assert first["sequence"] == 1
    assert first["previous_hash"] == GENESIS_HASH
    assert second["sequence"] == 2
    assert second["previous_hash"] == first["entry_hash"]
    assert report["valid"] is True
    assert report["entries_checked"] == 2
    assert report["last_entry_hash"] == second["entry_hash"]


def test_ledger_defaults_to_digest_only_and_payload_capture_is_opt_in(tmp_path):
    default_store = AuditStore(tmp_path / "default.sqlite3")
    request = {"private_value": "not stored by default"}
    first = default_store.append(
        run_id="default",
        operation="test",
        outcome="REJECTED",
        request_sha256=_digest(request),
        response={"status": "REJECTED"},
        trace=[],
        engine={},
        request_payload=request,
    )
    assert first["request"] is None

    payload_store = AuditStore(tmp_path / "payload.sqlite3", store_payloads=True)
    second = payload_store.append(
        run_id="payload",
        operation="test",
        outcome="EXACT_COMPUTATION",
        request_sha256=_digest(request),
        response={"status": "EXACT_COMPUTATION"},
        trace=[],
        engine={},
        request_payload=request,
    )
    assert second["request"] == request
    assert payload_store.verify()["valid"] is True


def test_ledger_rejects_update_and_delete(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    _append(store, 1)
    connection = sqlite3.connect(store.path)
    try:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute(
                "UPDATE audit_entries SET outcome = 'ACCEPTED' WHERE sequence = 1"
            )
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("DELETE FROM audit_entries WHERE sequence = 1")
    finally:
        connection.close()


def test_verifier_detects_manual_database_tampering(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    _append(store, 1)
    connection = sqlite3.connect(store.path)
    try:
        connection.execute("DROP TRIGGER audit_entries_no_update")
        connection.execute(
            "UPDATE audit_entries SET response_json = ? WHERE sequence = 1",
            ('{"value":999}',),
        )
        connection.commit()
    finally:
        connection.close()

    report = store.verify()
    assert report["valid"] is False
    assert "response_hash_mismatch_at:1" in report["errors"]
    assert "entry_hash_mismatch_at:1" in report["errors"]


def test_export_requires_valid_chain_and_does_not_overwrite(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    _append(store, 1)
    output = tmp_path / "export.jsonl"

    assert store.export_jsonl(output) == 1
    exported = json.loads(output.read_text(encoding="utf-8"))
    assert exported["entry_hash"] == store.verify()["last_entry_hash"]
    with pytest.raises(AuditStoreError, match="already exists"):
        store.export_jsonl(output)


def test_concurrent_appends_remain_ordered_and_verifiable(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda number: _append(store, number), range(24)))

    report = store.verify()
    assert report["valid"] is True
    assert report["entries_checked"] == 24
    assert [item["sequence"] for item in store.iter_entries()] == list(range(1, 25))


def test_http_success_and_rejections_are_persisted(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    runtime = SIRMRuntime()
    runtime.audit_store = store

    valid_task = {
        "kind": "scalar-expression",
        "field": "Q",
        "expression": {"op": "q", "numerator": "7", "denominator": "9"},
    }
    status, payload, _ = dispatch_post(
        "/v1/compute", json.dumps(valid_task).encode("utf-8"), runtime
    )
    assert status == 200
    assert json.loads(payload)["status"] == "EXACT_COMPUTATION"

    unsupported_task = {
        "kind": "matrix",
        "operation": "det",
        "field": "Q",
        "left": [[{"numerator": "1", "denominator": "1"}]],
    }
    status, payload, _ = dispatch_post(
        "/v1/compute", json.dumps(unsupported_task).encode("utf-8"), runtime
    )
    assert status == 422
    assert json.loads(payload)["status"] == "UNSUPPORTED"

    status, payload, _ = dispatch_post(
        "/v1/compute", b'{"kind":"scalar-expression","kind":"matrix"}', runtime
    )
    assert status == 400
    assert json.loads(payload)["status"] == "REJECTED"

    entries = list(store.iter_entries())
    assert [entry["outcome"] for entry in entries] == [
        "EXACT_COMPUTATION",
        "UNSUPPORTED",
        "REJECTED",
    ]
    assert all(entry["request"] is None for entry in entries)
    assert store.verify()["valid"] is True


def test_ledger_reopens_and_continues_the_existing_hash_chain(tmp_path):
    database_path = tmp_path / "audit.sqlite3"
    first_store = AuditStore(database_path)
    first = _append(first_store, 1)

    reopened_store = AuditStore(database_path)
    assert reopened_store.status()["integrity"] == "verified_at_startup"
    assert reopened_store.status()["verified_entries_at_startup"] == 1

    second = _append(reopened_store, 2)
    report = reopened_store.verify()

    assert second["sequence"] == 2
    assert second["previous_hash"] == first["entry_hash"]
    assert report["valid"] is True
    assert report["entries_checked"] == 2
    assert reopened_store.status()["entry_count"] == 2


def test_service_startup_refuses_a_tampered_ledger(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    _append(store, 1)
    database_path = store.path
    connection = sqlite3.connect(database_path)
    try:
        connection.execute("DROP TRIGGER audit_entries_no_update")
        connection.execute(
            "UPDATE audit_entries SET response_json = ? WHERE sequence = 1",
            ('{"value":999}',),
        )
        connection.commit()
    finally:
        connection.close()

    with pytest.raises(AuditStoreError, match="startup integrity verification"):
        AuditStore(database_path)


def test_audit_cli_can_report_a_tampered_ledger(tmp_path, capsys):
    from sirm_core.cli import main

    store = AuditStore(tmp_path / "audit.sqlite3")
    _append(store, 1)
    connection = sqlite3.connect(store.path)
    try:
        connection.execute("DROP TRIGGER audit_entries_no_update")
        connection.execute(
            "UPDATE audit_entries SET response_json = ? WHERE sequence = 1",
            ('{"value":999}',),
        )
        connection.commit()
    finally:
        connection.close()

    exit_code = main(["audit", "verify", "--db", str(store.path)])
    captured = capsys.readouterr()
    report = json.loads(captured.out)

    assert exit_code == 2
    assert report["valid"] is False
    assert "response_hash_mismatch_at:1" in report["errors"]


def test_health_reports_audit_configuration_without_exposing_path(tmp_path):
    store = AuditStore(tmp_path / "private" / "audit.sqlite3")
    runtime = SIRMRuntime()
    runtime.audit_store = store

    status, payload, _ = dispatch_get("/v1/health", runtime)
    data = json.loads(payload)

    assert status == 200
    assert data["audit"]["configured"] is True
    assert data["audit"]["backend"] == "sqlite"
    assert data["audit"]["entry_count"] == 0
    assert data["audit"]["integrity"] == "verified_at_startup"
    assert data["audit"]["verified_entries_at_startup"] == 0
    assert str(tmp_path) not in payload.decode("utf-8")


def test_request_is_not_released_when_audit_write_fails():
    class BrokenStore:
        def append(self, **kwargs):
            raise AuditStoreError("simulated disk failure")

    runtime = SIRMRuntime()
    runtime.audit_store = BrokenStore()
    task = {
        "kind": "scalar-expression",
        "field": "Q",
        "expression": {"op": "q", "numerator": "1", "denominator": "1"},
    }

    status, payload, _ = dispatch_post(
        "/v1/compute", json.dumps(task).encode("utf-8"), runtime
    )

    assert status == 503
    response = json.loads(payload)
    assert response["status"] == "REJECTED"
    assert response["error_detail"]["code"] == "AUDIT_PERSISTENCE_FAILED"
    assert "result was not released" in response["error"]



def test_audit_storage_ceiling_rejects_before_committing_an_entry(tmp_path):
    store = AuditStore(tmp_path / "limited.sqlite3", max_bytes=65536)
    request = {"task": "large response"}
    with pytest.raises(AuditStoreError, match="storage limit"):
        store.append(
            run_id="over-limit",
            operation="test",
            outcome="EXACT_COMPUTATION",
            request_sha256=_digest(request),
            response={"result": "x" * 70000},
            trace=[],
            engine={},
        )
    assert store.status()["entry_count"] == 0
    assert store.verify()["valid"] is True


def test_audit_storage_limit_is_configurable_from_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("SIRM_AUDIT_MAX_BYTES", "65536")
    store = AuditStore(tmp_path / "configured.sqlite3")
    assert store.status()["max_bytes"] == 65536
    with pytest.raises(AuditStoreError, match="at least 65536"):
        AuditStore(tmp_path / "invalid.sqlite3", max_bytes=1)



def test_backup_creates_consistent_hmac_authenticated_snapshot_and_restores(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    _append(store, 1)
    _append(store, 2)
    key_file = tmp_path / "audit-backup.key"
    key_file.write_bytes(b"k" * 32)
    key_file.chmod(0o600)
    backup_dir = tmp_path / "backup-001"

    created = store.create_backup(backup_dir, key_file=key_file)
    verified = AuditStore.verify_backup(backup_dir, key_file=key_file)

    assert created["authenticated"] is True
    assert verified["valid"] is True
    assert verified["authenticated"] is True
    assert verified["entries_checked"] == 2
    assert (backup_dir / "audit.sqlite3").stat().st_mode & 0o777 == 0o600
    assert (backup_dir / "manifest.json").stat().st_mode & 0o777 == 0o600

    restored_path = tmp_path / "restored.sqlite3"
    restored = AuditStore.restore_backup(backup_dir, restored_path, key_file=key_file)
    restored_store = AuditStore(restored_path)
    assert restored["restored"] is True
    assert restored["authenticated_backup"] is True
    assert restored_store.verify()["entries_checked"] == 2
    third = _append(restored_store, 3)
    assert third["sequence"] == 3
    assert restored_store.verify()["valid"] is True


def test_backup_verification_rejects_missing_or_wrong_hmac_key(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    _append(store, 1)
    key_file = tmp_path / "audit-backup.key"
    key_file.write_bytes(b"a" * 32)
    key_file.chmod(0o600)
    wrong_key = tmp_path / "wrong.key"
    wrong_key.write_bytes(b"b" * 32)
    wrong_key.chmod(0o600)
    backup_dir = tmp_path / "signed"
    store.create_backup(backup_dir, key_file=key_file)

    with pytest.raises(AuditStoreError, match="requires its HMAC key"):
        AuditStore.verify_backup(backup_dir)
    with pytest.raises(AuditStoreError, match="HMAC verification failed"):
        AuditStore.verify_backup(backup_dir, key_file=wrong_key)


def test_backup_verification_rejects_manifest_and_database_tampering(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    _append(store, 1)
    backup_dir = tmp_path / "tampered"
    store.create_backup(backup_dir)

    manifest_path = backup_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["entries_checked"] = 99
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(AuditStoreError, match="manifest does not match"):
        AuditStore.verify_backup(backup_dir)

    manifest["database_sha256"] = "0" * 64
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(AuditStoreError, match="database digest mismatch"):
        AuditStore.verify_backup(backup_dir)


def test_backup_refuses_overwrite_and_restore_refuses_existing_database(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    _append(store, 1)
    backup_dir = tmp_path / "backup"
    store.create_backup(backup_dir)
    with pytest.raises(AuditStoreError, match="already exists"):
        store.create_backup(backup_dir)

    existing = tmp_path / "existing.sqlite3"
    existing.write_bytes(b"keep")
    with pytest.raises(AuditStoreError, match="already exists"):
        AuditStore.restore_backup(backup_dir, existing)
    assert existing.read_bytes() == b"keep"


def test_unsigned_backup_is_explicitly_reported_as_unauthenticated(tmp_path):
    store = AuditStore(tmp_path / "audit.sqlite3")
    _append(store, 1)
    backup_dir = tmp_path / "unsigned"
    store.create_backup(backup_dir)
    report = AuditStore.verify_backup(backup_dir)
    assert report["valid"] is True
    assert report["authenticated"] is False


def test_backup_cli_commands_create_verify_and_restore(tmp_path, capsys):
    from sirm_core.cli import main

    database = tmp_path / "audit.sqlite3"
    store = AuditStore(database)
    _append(store, 1)
    key_file = tmp_path / "audit.key"
    key_file.write_bytes(b"z" * 32)
    key_file.chmod(0o600)
    backup_dir = tmp_path / "backup"
    restored_db = tmp_path / "restored.sqlite3"

    assert main([
        "audit", "backup", "--db", str(database),
        "--output-dir", str(backup_dir), "--key-file", str(key_file),
    ]) == 0
    assert json.loads(capsys.readouterr().out)["authenticated"] is True

    assert main([
        "audit", "verify-backup", "--backup-dir", str(backup_dir),
        "--key-file", str(key_file),
    ]) == 0
    assert json.loads(capsys.readouterr().out)["valid"] is True

    assert main([
        "audit", "restore", "--backup-dir", str(backup_dir),
        "--to", str(restored_db), "--key-file", str(key_file),
    ]) == 0
    assert json.loads(capsys.readouterr().out)["restored"] is True
    assert AuditStore(restored_db).verify()["valid"] is True
