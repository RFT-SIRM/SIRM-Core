# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""Durable, append-only audit ledger with a verifiable hash chain."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import sqlite3
from threading import RLock
from typing import Any, Iterator

GENESIS_HASH = "0" * 64
SCHEMA_VERSION = 1
DEFAULT_MAX_BYTES = 1024 * 1024 * 1024
MAX_ENTRY_BYTES = 4 * 1024 * 1024


class AuditStoreError(RuntimeError):
    """Audit persistence or integrity verification failed."""


def _canonical_json(value: Any) -> str:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError) as exc:
        raise AuditStoreError("audit record is not canonical JSON data") from exc


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _ensure_private_directory(path: Path) -> None:
    """Create missing directories from the top down with owner-only access."""
    missing: list[Path] = []
    current = path
    while not current.exists():
        if current == current.parent:
            raise AuditStoreError("could not resolve audit storage directory")
        missing.append(current)
        current = current.parent

    for directory in reversed(missing):
        created = False
        try:
            directory.mkdir(mode=0o700)
            created = True
        except FileExistsError:
            if not directory.is_dir():
                raise AuditStoreError("audit storage parent is not a directory")
        if created and os.name == "posix":
            os.chmod(directory, 0o700)


def default_audit_path() -> Path:
    """Return the per-user persistent state path, honoring SIRM_AUDIT_DB and XDG."""
    configured = os.environ.get("SIRM_AUDIT_DB")
    if configured:
        return Path(configured).expanduser()
    state_home = os.environ.get("XDG_STATE_HOME")
    root = Path(state_home).expanduser() if state_home else Path.home() / ".local" / "state"
    return root / "sirm-core" / "audit.sqlite3"


class AuditStore:
    """SQLite-backed append-only audit ledger.

    Request payloads are omitted by default. The canonical request digest,
    response, engine metadata, outcome, and execution trace are always stored.
    """

    def __init__(
        self,
        path: str | Path,
        *,
        store_payloads: bool = False,
        create: bool = True,
        max_bytes: int | None = None,
        verify_on_open: bool = True,
    ) -> None:
        self.path = Path(path).expanduser()
        self.store_payloads = store_payloads
        self._startup_verification: dict[str, Any] | None = None
        configured_limit = os.environ.get("SIRM_AUDIT_MAX_BYTES")
        if max_bytes is None:
            try:
                max_bytes = int(configured_limit) if configured_limit else DEFAULT_MAX_BYTES
            except ValueError as exc:
                raise AuditStoreError("SIRM_AUDIT_MAX_BYTES must be a positive integer") from exc
        if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 65536:
            raise AuditStoreError("audit max_bytes must be an integer of at least 65536")
        self.max_bytes = max_bytes
        self._lock = RLock()

        if self.path.is_symlink():
            raise AuditStoreError("audit database path must not be a symbolic link")
        if not self.path.exists():
            if not create:
                raise AuditStoreError("audit database does not exist")
            try:
                _ensure_private_directory(self.path.parent)
                descriptor = os.open(
                    self.path,
                    os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                    0o600,
                )
                os.close(descriptor)
            except FileExistsError:
                pass
            except OSError as exc:
                raise AuditStoreError("could not create audit database") from exc
        if self.path.is_symlink() or not self.path.is_file():
            raise AuditStoreError("audit database must be a regular file")
        try:
            if os.name == "posix":
                os.chmod(self.path, 0o600)
            self._initialize()
        except (OSError, sqlite3.Error) as exc:
            raise AuditStoreError("could not initialize audit database") from exc

        if verify_on_open:
            report = self.verify()
            if not report["valid"]:
                raise AuditStoreError(
                    "audit ledger failed startup integrity verification: "
                    + "; ".join(report["errors"][:5])
                )
            self._startup_verification = report

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            self.path,
            timeout=10,
            isolation_level=None,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 10000")
        connection.execute("PRAGMA journal_mode = DELETE")
        connection.execute("PRAGMA synchronous = FULL")
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        connection = self._connect()
        try:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA_VERSION:
                raise AuditStoreError("audit database schema is newer than this runtime")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS audit_entries (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at_utc TEXT NOT NULL,
                    run_id TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    evidence_label TEXT,
                    request_sha256 TEXT NOT NULL,
                    response_sha256 TEXT NOT NULL,
                    engine_json TEXT NOT NULL,
                    trace_json TEXT NOT NULL,
                    response_json TEXT NOT NULL,
                    request_json TEXT,
                    previous_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL UNIQUE
                );
                CREATE TRIGGER IF NOT EXISTS audit_entries_no_update
                BEFORE UPDATE ON audit_entries
                BEGIN
                    SELECT RAISE(ABORT, 'audit entries are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS audit_entries_no_delete
                BEFORE DELETE ON audit_entries
                BEGIN
                    SELECT RAISE(ABORT, 'audit entries are append-only');
                END;
                """
            )
            if version == 0:
                connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        finally:
            connection.close()

    @staticmethod
    def _entry_hash(record: dict[str, Any]) -> str:
        return _sha256(_canonical_json(record).encode("utf-8"))

    def append(
        self,
        *,
        run_id: str,
        operation: str,
        outcome: str,
        request_sha256: str,
        response: dict[str, Any],
        trace: list[dict[str, Any]],
        engine: dict[str, Any],
        evidence_label: str | None = None,
        request_payload: Any | None = None,
    ) -> dict[str, Any]:
        """Append one completed or rejected request and return its ledger entry."""
        if (
            len(request_sha256) != 64
            or any(character not in "0123456789abcdef" for character in request_sha256)
        ):
            raise AuditStoreError("request_sha256 must be a lowercase SHA-256 digest")

        created_at = datetime.now(timezone.utc).isoformat()
        response_json = _canonical_json(response)
        response_sha256 = _sha256(response_json.encode("utf-8"))
        engine_json = _canonical_json(engine)
        trace_json = _canonical_json(trace)
        request_json = (
            _canonical_json(request_payload)
            if self.store_payloads and request_payload is not None
            else None
        )
        entry_bytes = sum(
            len(value.encode("utf-8"))
            for value in (response_json, engine_json, trace_json, request_json or "")
        ) + len(run_id.encode("utf-8")) + len(operation.encode("utf-8")) + 2048
        if entry_bytes > MAX_ENTRY_BYTES:
            raise AuditStoreError(
                f"audit entry exceeds the {MAX_ENTRY_BYTES}-byte per-entry limit"
            )

        with self._lock:
            connection = self._connect()
            try:
                connection.execute("BEGIN IMMEDIATE")
                page_count = int(connection.execute("PRAGMA page_count").fetchone()[0])
                page_size = int(connection.execute("PRAGMA page_size").fetchone()[0])
                allocated_bytes = page_count * page_size
                if allocated_bytes + entry_bytes + 2 * page_size > self.max_bytes:
                    raise AuditStoreError("audit storage limit reached; no result was released")
                previous = connection.execute(
                    "SELECT sequence, entry_hash FROM audit_entries "
                    "ORDER BY sequence DESC LIMIT 1"
                ).fetchone()
                sequence = 1 if previous is None else int(previous["sequence"]) + 1
                previous_hash = GENESIS_HASH if previous is None else previous["entry_hash"]
                record = {
                    "schema_version": SCHEMA_VERSION,
                    "sequence": sequence,
                    "created_at_utc": created_at,
                    "run_id": run_id,
                    "operation": operation,
                    "outcome": outcome,
                    "evidence_label": evidence_label,
                    "request_sha256": request_sha256,
                    "response_sha256": response_sha256,
                    "engine": json.loads(engine_json),
                    "trace": json.loads(trace_json),
                    "response": json.loads(response_json),
                    "request": json.loads(request_json) if request_json is not None else None,
                    "previous_hash": previous_hash,
                }
                entry_hash = self._entry_hash(record)
                connection.execute(
                    """
                    INSERT INTO audit_entries (
                        sequence, created_at_utc, run_id, operation, outcome,
                        evidence_label, request_sha256, response_sha256,
                        engine_json, trace_json, response_json, request_json,
                        previous_hash, entry_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        sequence,
                        created_at,
                        run_id,
                        operation,
                        outcome,
                        evidence_label,
                        request_sha256,
                        response_sha256,
                        engine_json,
                        trace_json,
                        response_json,
                        request_json,
                        previous_hash,
                        entry_hash,
                    ),
                )
                committed_page_count = int(
                    connection.execute("PRAGMA page_count").fetchone()[0]
                )
                committed_page_size = int(
                    connection.execute("PRAGMA page_size").fetchone()[0]
                )
                if committed_page_count * committed_page_size > self.max_bytes:
                    raise AuditStoreError(
                        "audit storage limit reached; no result was released"
                    )
                connection.commit()
                record["entry_hash"] = entry_hash
                return record
            except AuditStoreError:
                connection.rollback()
                raise
            except sqlite3.Error as exc:
                connection.rollback()
                raise AuditStoreError("could not append audit record") from exc
            finally:
                connection.close()

    @staticmethod
    def _record_from_row(row: sqlite3.Row) -> dict[str, Any]:
        try:
            engine = json.loads(row["engine_json"])
            trace = json.loads(row["trace_json"])
            response = json.loads(row["response_json"])
            request = (
                json.loads(row["request_json"])
                if row["request_json"] is not None
                else None
            )
        except (TypeError, ValueError) as exc:
            raise AuditStoreError("audit record contains invalid JSON") from exc
        return {
            "schema_version": SCHEMA_VERSION,
            "sequence": row["sequence"],
            "created_at_utc": row["created_at_utc"],
            "run_id": row["run_id"],
            "operation": row["operation"],
            "outcome": row["outcome"],
            "evidence_label": row["evidence_label"],
            "request_sha256": row["request_sha256"],
            "response_sha256": row["response_sha256"],
            "engine": engine,
            "trace": trace,
            "response": response,
            "request": request,
            "previous_hash": row["previous_hash"],
            "entry_hash": row["entry_hash"],
        }

    def verify(self) -> dict[str, Any]:
        """Check SQLite consistency, sequence continuity, and every chain link."""
        errors: list[str] = []
        checked = 0
        previous_hash = GENESIS_HASH
        expected_sequence = 1
        with self._lock:
            connection = self._connect()
            try:
                integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
                if integrity != "ok":
                    errors.append(f"sqlite_integrity: {integrity}")
                rows = connection.execute(
                    "SELECT * FROM audit_entries ORDER BY sequence ASC"
                ).fetchall()
                for row in rows:
                    checked += 1
                    try:
                        record = self._record_from_row(row)
                        if record["sequence"] != expected_sequence:
                            errors.append(f"sequence_gap_at:{record['sequence']}")
                        if record["previous_hash"] != previous_hash:
                            errors.append(
                                f"previous_hash_mismatch_at:{record['sequence']}"
                            )
                        response_bytes = _canonical_json(
                            record["response"]
                        ).encode("utf-8")
                        if _sha256(response_bytes) != record["response_sha256"]:
                            errors.append(
                                f"response_hash_mismatch_at:{record['sequence']}"
                            )
                        unsigned = {
                            key: value for key, value in record.items()
                            if key != "entry_hash"
                        }
                        calculated = self._entry_hash(unsigned)
                        if calculated != record["entry_hash"]:
                            errors.append(f"entry_hash_mismatch_at:{record['sequence']}")
                        if record["request"] is not None:
                            request_bytes = _canonical_json(
                                record["request"]
                            ).encode("utf-8")
                            if _sha256(request_bytes) != record["request_sha256"]:
                                errors.append(
                                    f"request_hash_mismatch_at:{record['sequence']}"
                                )
                        previous_hash = record["entry_hash"]
                        expected_sequence += 1
                    except AuditStoreError as exc:
                        errors.append(f"invalid_record_at:{row['sequence']}:{exc}")
                        break
                last_hash = previous_hash
            except sqlite3.Error as exc:
                raise AuditStoreError("could not verify audit database") from exc
            finally:
                connection.close()
        return {
            "valid": not errors,
            "entries_checked": checked,
            "last_entry_hash": last_hash,
            "errors": errors,
        }

    def status(self) -> dict[str, Any]:
        """Return non-sensitive ledger configuration and record-count metadata."""
        with self._lock:
            connection = self._connect()
            try:
                row = connection.execute(
                    "SELECT COUNT(*) AS count FROM audit_entries"
                ).fetchone()
                count = int(row["count"])
                page_count = int(connection.execute("PRAGMA page_count").fetchone()[0])
                page_size = int(connection.execute("PRAGMA page_size").fetchone()[0])
                storage_bytes = page_count * page_size
            except sqlite3.Error as exc:
                raise AuditStoreError("could not read audit status") from exc
            finally:
                connection.close()
        startup = self._startup_verification
        return {
            "configured": True,
            "backend": "sqlite",
            "integrity": (
                "verified_at_startup" if startup is not None else "not_checked"
            ),
            "verified_entries_at_startup": (
                startup["entries_checked"] if startup is not None else None
            ),
            "hash_chain": "sha256",
            "entry_count": count,
            "storage_bytes": storage_bytes,
            "max_bytes": self.max_bytes,
            "max_entry_bytes": MAX_ENTRY_BYTES,
            "request_payload_capture": self.store_payloads,
            "retention": "operator_managed",
        }

    def iter_entries(self) -> Iterator[dict[str, Any]]:
        """Yield a stable snapshot of stored entries in sequence order."""
        with self._lock:
            connection = self._connect()
            try:
                rows = connection.execute(
                    "SELECT * FROM audit_entries ORDER BY sequence ASC"
                ).fetchall()
            except sqlite3.Error as exc:
                raise AuditStoreError("could not read audit database") from exc
            finally:
                connection.close()
        for row in rows:
            yield self._record_from_row(row)

    @staticmethod
    def _load_hmac_key(key_file: str | Path | None) -> bytes | None:
        if key_file is None:
            return None
        path = Path(key_file).expanduser()
        if path.is_symlink() or not path.is_file():
            raise AuditStoreError("audit HMAC key must be a regular, non-symlink file")
        try:
            metadata = path.stat()
            if os.name == "posix" and metadata.st_mode & 0o077:
                raise AuditStoreError(
                    "audit HMAC key permissions must not grant group or other access"
                )
            key = path.read_bytes()
        except OSError as exc:
            raise AuditStoreError("could not read audit HMAC key") from exc
        if len(key) < 32:
            raise AuditStoreError("audit HMAC key must contain at least 32 bytes")
        return key

    @staticmethod
    def _file_sha256(path: Path) -> str:
        digest = hashlib.sha256()
        try:
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
        except OSError as exc:
            raise AuditStoreError("could not hash audit backup file") from exc
        return digest.hexdigest()

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        if os.name == "posix":
            descriptor = os.open(path, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)

    def create_backup(
        self,
        output_dir: str | Path,
        *,
        key_file: str | Path | None = None,
    ) -> dict[str, Any]:
        """Create and verify a SQLite snapshot; the database contents are not encrypted."""
        destination = Path(output_dir).expanduser()
        if destination.is_symlink() or destination.exists():
            raise AuditStoreError("audit backup destination already exists or is unsafe")
        key = self._load_hmac_key(key_file)
        _ensure_private_directory(destination.parent)
        try:
            destination.mkdir(mode=0o700)
            if os.name == "posix":
                os.chmod(destination, 0o700)
        except FileExistsError as exc:
            raise AuditStoreError("audit backup destination already exists") from exc
        except OSError as exc:
            raise AuditStoreError("could not create audit backup directory") from exc

        database_path = destination / "audit.sqlite3"
        manifest_path = destination / "manifest.json"
        try:
            source_report = self.verify()
            if not source_report["valid"]:
                raise AuditStoreError("source audit chain is invalid; backup refused")

            descriptor = os.open(
                database_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
            )
            os.close(descriptor)
            source = self._connect()
            target = sqlite3.connect(database_path, timeout=10)
            try:
                source.backup(target)
                target.commit()
            except sqlite3.Error as exc:
                raise AuditStoreError("could not create consistent SQLite backup") from exc
            finally:
                target.close()
                source.close()
            if os.name == "posix":
                os.chmod(database_path, 0o600)

            snapshot = AuditStore(
                database_path,
                create=False,
                verify_on_open=False,
                max_bytes=max(self.max_bytes, database_path.stat().st_size + 65536),
            )
            report = snapshot.verify()
            if not report["valid"]:
                raise AuditStoreError("backup snapshot failed audit-chain verification")

            manifest: dict[str, Any] = {
                "backup_format_version": 1,
                "created_at_utc": datetime.now(timezone.utc).isoformat(),
                "database_file": "audit.sqlite3",
                "database_sha256": self._file_sha256(database_path),
                "schema_version": SCHEMA_VERSION,
                "entries_checked": report["entries_checked"],
                "last_entry_hash": report["last_entry_hash"],
                "authentication": "HMAC-SHA256" if key is not None else "none",
            }
            if key is not None:
                manifest["auth_tag"] = hmac.new(
                    key,
                    _canonical_json(manifest).encode("utf-8"),
                    hashlib.sha256,
                ).hexdigest()
            encoded = (_canonical_json(manifest) + "\n").encode("utf-8")
            descriptor = os.open(
                manifest_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
            )
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            with database_path.open("rb") as stream:
                os.fsync(stream.fileno())
            self._fsync_directory(destination)
            self._fsync_directory(destination.parent)
            return {
                "backup_dir": str(destination),
                "database_sha256": manifest["database_sha256"],
                "entries_checked": report["entries_checked"],
                "last_entry_hash": report["last_entry_hash"],
                "authenticated": key is not None,
            }
        except (AuditStoreError, OSError, sqlite3.Error, ValueError) as exc:
            try:
                for item in destination.iterdir():
                    if item.is_file() or item.is_symlink():
                        item.unlink(missing_ok=True)
                destination.rmdir()
            except OSError:
                pass
            if isinstance(exc, AuditStoreError):
                raise
            raise AuditStoreError("could not complete audit backup") from exc

    @classmethod
    def verify_backup(
        cls,
        backup_dir: str | Path,
        *,
        key_file: str | Path | None = None,
    ) -> dict[str, Any]:
        """Verify backup digest, optional HMAC, SQLite integrity, and the audit chain."""
        directory = Path(backup_dir).expanduser()
        if directory.is_symlink() or not directory.is_dir():
            raise AuditStoreError("audit backup must be a regular directory")
        manifest_path = directory / "manifest.json"
        database_path = directory / "audit.sqlite3"
        if (
            manifest_path.is_symlink()
            or database_path.is_symlink()
            or not manifest_path.is_file()
            or not database_path.is_file()
        ):
            raise AuditStoreError("audit backup is missing required regular files")
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AuditStoreError("audit backup manifest is unreadable") from exc
        if not isinstance(manifest, dict) or manifest.get("backup_format_version") != 1:
            raise AuditStoreError("unsupported audit backup manifest")
        if manifest.get("database_file") != "audit.sqlite3":
            raise AuditStoreError("invalid database filename in audit manifest")
        if manifest.get("schema_version") != SCHEMA_VERSION:
            raise AuditStoreError("unsupported audit backup schema version")

        database_digest = cls._file_sha256(database_path)
        if not hmac.compare_digest(
            str(manifest.get("database_sha256", "")), database_digest
        ):
            raise AuditStoreError("audit backup database digest mismatch")

        authentication = manifest.get("authentication")
        authenticated = False
        if authentication == "HMAC-SHA256":
            key = cls._load_hmac_key(key_file)
            if key is None:
                raise AuditStoreError("this backup requires its HMAC key for verification")
            auth_tag = manifest.get("auth_tag")
            unsigned = {name: value for name, value in manifest.items() if name != "auth_tag"}
            expected = hmac.new(
                key, _canonical_json(unsigned).encode("utf-8"), hashlib.sha256
            ).hexdigest()
            if not isinstance(auth_tag, str) or not hmac.compare_digest(auth_tag, expected):
                raise AuditStoreError("audit backup HMAC verification failed")
            authenticated = True
        elif authentication == "none":
            if "auth_tag" in manifest:
                raise AuditStoreError("unsigned audit backup must not contain an auth tag")
            if key_file is not None:
                raise AuditStoreError("an HMAC key was supplied for an unsigned backup")
        else:
            raise AuditStoreError("unsupported audit backup authentication scheme")

        snapshot = cls(database_path, create=False, verify_on_open=False)
        report = snapshot.verify()
        if not report["valid"]:
            raise AuditStoreError("audit backup ledger integrity verification failed")
        if (
            report["entries_checked"] != manifest.get("entries_checked")
            or report["last_entry_hash"] != manifest.get("last_entry_hash")
        ):
            raise AuditStoreError("audit backup manifest does not match the ledger")
        return {
            "valid": True,
            "authenticated": authenticated,
            "database_sha256": database_digest,
            "entries_checked": report["entries_checked"],
            "last_entry_hash": report["last_entry_hash"],
            "backup_dir": str(directory),
        }

    @classmethod
    def restore_backup(
        cls,
        backup_dir: str | Path,
        destination: str | Path,
        *,
        key_file: str | Path | None = None,
    ) -> dict[str, Any]:
        """Restore a verified backup to a new database path without overwriting."""
        verification = cls.verify_backup(backup_dir, key_file=key_file)
        destination_path = Path(destination).expanduser()
        if destination_path.is_symlink() or destination_path.exists():
            raise AuditStoreError("audit restore destination already exists or is unsafe")
        _ensure_private_directory(destination_path.parent)
        try:
            descriptor = os.open(
                destination_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
            )
            os.close(descriptor)
            source = sqlite3.connect(Path(backup_dir).expanduser() / "audit.sqlite3")
            target = sqlite3.connect(destination_path)
            try:
                source.backup(target)
                target.commit()
            except sqlite3.Error as exc:
                raise AuditStoreError("could not restore SQLite audit database") from exc
            finally:
                target.close()
                source.close()
            if os.name == "posix":
                os.chmod(destination_path, 0o600)
            restored = cls(destination_path, create=False, verify_on_open=False)
            report = restored.verify()
            if (
                not report["valid"]
                or report["entries_checked"] != verification["entries_checked"]
                or report["last_entry_hash"] != verification["last_entry_hash"]
            ):
                raise AuditStoreError("restored audit database failed verification")
            with destination_path.open("rb") as stream:
                os.fsync(stream.fileno())
            cls._fsync_directory(destination_path.parent)
            return {
                "restored": True,
                "destination": str(destination_path),
                "entries_checked": report["entries_checked"],
                "last_entry_hash": report["last_entry_hash"],
                "authenticated_backup": verification["authenticated"],
            }
        except (AuditStoreError, OSError, sqlite3.Error) as exc:
            destination_path.unlink(missing_ok=True)
            if isinstance(exc, AuditStoreError):
                raise
            raise AuditStoreError("could not restore audit backup") from exc

    def export_jsonl(self, output_path: str | Path) -> int:
        """Export a verified ledger to a new, owner-readable JSONL file."""
        report = self.verify()
        if not report["valid"]:
            raise AuditStoreError("audit chain verification failed; export refused")
        destination = Path(output_path).expanduser()
        if destination.is_symlink():
            raise AuditStoreError("audit export path must not be a symbolic link")
        descriptor: int | None = None
        created = False
        try:
            _ensure_private_directory(destination.parent)
            descriptor = os.open(
                destination,
                os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                0o600,
            )
            created = True
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
                descriptor = None
                count = 0
                for entry in self.iter_entries():
                    stream.write(_canonical_json(entry))
                    stream.write("\n")
                    count += 1
                stream.flush()
                os.fsync(stream.fileno())
            if os.name == "posix":
                directory_fd = os.open(destination.parent, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            return count
        except FileExistsError as exc:
            raise AuditStoreError("audit export file already exists") from exc
        except (OSError, AuditStoreError) as exc:
            if created:
                destination.unlink(missing_ok=True)
            if isinstance(exc, AuditStoreError):
                raise
            raise AuditStoreError("could not write audit export") from exc
        finally:
            if descriptor is not None:
                os.close(descriptor)
