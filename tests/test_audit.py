# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

import hashlib
import json
import sqlite3
from pathlib import Path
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
    recorded_payload = request if payload is None else payload
    return store.append(
        run_id=f"run-{number}",
        operation="test",
        outcome="EXACT_COMPUTATION",
        request_sha256=_digest(recorded_payload),
        response={"value": number},
        trace=[{"sequence": 1, "stage": "test", "status": "PASS"}],
        engine={"name": "test-engine", "version": "1"},
        evidence_label="EXACT_COMPUTATION",
        request_payload=recorded_payload,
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


def test_verified_audit_backup_can_be_verified_and_restored(tmp_path):
    active_path = tmp_path / "active.sqlite3"
    active = AuditStore(active_path)
    first = _append(active, 1)
    second = _append(active, 2)

    backup_path = tmp_path / "backups" / "audit-2026-12-25.sqlite3"
    backup = active.backup_verified(backup_path)
    verification = AuditStore.verify_backup(backup_path)

    assert backup["valid"] is True
    assert backup["entry_count"] == 2
    assert backup["last_entry_hash"] == second["entry_hash"]
    assert verification["valid"] is True
    assert verification["entry_count"] == 2
    assert verification["last_entry_hash"] == second["entry_hash"]
    assert active.verify()["last_entry_hash"] == second["entry_hash"]

    restored = AuditStore(backup_path, create=False)
    third = _append(restored, 3)
    assert third["sequence"] == 3
    assert third["previous_hash"] == second["entry_hash"]
    assert restored.verify()["valid"] is True


def test_audit_backup_is_digest_only_when_payload_capture_is_disabled(tmp_path):
    store = AuditStore(tmp_path / "active.sqlite3")
    _append(store, 1, payload={"sensitive": "do not store"})
    backup_path = tmp_path / "backup.sqlite3"

    report = store.backup_verified(backup_path)
    verified = AuditStore.verify_backup(backup_path)
    restored = AuditStore(backup_path, create=False)

    assert report["request_payloads_present"] is False
    assert verified["valid"] is True
    assert all(entry["request"] is None for entry in restored.iter_entries())


def test_audit_backup_verification_detects_database_tampering(tmp_path):
    store = AuditStore(tmp_path / "active.sqlite3")
    _append(store, 1)
    backup_path = tmp_path / "backup.sqlite3"
    store.backup_verified(backup_path)

    with backup_path.open("ab") as stream:
        stream.write(b"tampered")

    with pytest.raises(AuditStoreError, match="SHA-256"):
        AuditStore.verify_backup(backup_path)


def test_audit_backup_refuses_to_overwrite_database_or_manifest(tmp_path):
    store = AuditStore(tmp_path / "active.sqlite3")
    _append(store, 1)
    backup_path = tmp_path / "backup.sqlite3"

    backup_path.write_bytes(b"existing")
    with pytest.raises(AuditStoreError, match="already exists"):
        store.backup_verified(backup_path)
    backup_path.unlink()

    manifest_path = Path(str(backup_path) + ".manifest.json")
    manifest_path.write_text("{}", encoding="utf-8")
    with pytest.raises(AuditStoreError, match="already exists"):
        store.backup_verified(backup_path)
    assert not backup_path.exists()


def test_audit_backup_cli_creates_and_verifies_backup(tmp_path, capsys):
    from sirm_core.cli import main

    active_path = tmp_path / "active.sqlite3"
    store = AuditStore(active_path)
    _append(store, 1)
    backup_path = tmp_path / "backups" / "audit.sqlite3"

    backup_exit = main([
        "audit", "backup", "--db", str(active_path), "--output", str(backup_path)
    ])
    backup_output = json.loads(capsys.readouterr().out)
    verify_exit = main(["audit", "verify-backup", "--db", str(backup_path)])
    verify_output = json.loads(capsys.readouterr().out)

    assert backup_exit == 0
    assert backup_output["entry_count"] == 1
    assert verify_exit == 0
    assert verify_output["valid"] is True


def test_verified_backup_refuses_a_corrupted_source_without_creating_files(tmp_path):
    store = AuditStore(tmp_path / "active.sqlite3")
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

    output = tmp_path / "backup.sqlite3"
    with pytest.raises(AuditStoreError, match="active audit chain is invalid"):
        store.backup_verified(output)
    assert not output.exists()
    assert not Path(str(output) + ".manifest.json").exists()


def test_backup_manifest_record_count_is_verified(tmp_path):
    store = AuditStore(tmp_path / "active.sqlite3")
    _append(store, 1)
    backup_path = tmp_path / "backup.sqlite3"
    store.backup_verified(backup_path)
    manifest_path = Path(str(backup_path) + ".manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["entry_count"] = 99
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(AuditStoreError, match="record count"):
        AuditStore.verify_backup(backup_path)


def test_backup_manifest_records_existing_request_payloads(tmp_path):
    store = AuditStore(tmp_path / "active.sqlite3", store_payloads=True)
    _append(store, 1, payload={"private": "captured by explicit opt-in"})
    backup_path = tmp_path / "backup.sqlite3"

    store.backup_verified(backup_path)
    manifest = json.loads(
        Path(str(backup_path) + ".manifest.json").read_text(encoding="utf-8")
    )
    report = AuditStore.verify_backup(backup_path)

    assert manifest["request_payloads_present"] is True
    assert report["valid"] is True
    restored = AuditStore(backup_path, create=False)
    assert list(restored.iter_entries())[0]["request"] == {
        "private": "captured by explicit opt-in"
    }
