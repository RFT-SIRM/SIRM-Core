# Durable audit ledger

## Purpose

The HTTP service writes one audit entry for each POST request that reaches the request dispatcher. The ledger records successful computations, proof-verification outcomes, unsupported operations, contract rejections, malformed JSON, unknown endpoints, and oversized bodies. A configured ledger is part of the response path: when the database write fails, the service returns `503 AUDIT_PERSISTENCE_FAILED` and does not release a computed result.

## Storage location

The default database path is:

1. `SIRM_AUDIT_DB`, when set;
2. `$XDG_STATE_HOME/sirm-core/audit.sqlite3`, when `XDG_STATE_HOME` is set;
3. `~/.local/state/sirm-core/audit.sqlite3` otherwise.

Override the path with `sirm-core serve --audit-db /absolute/path/audit.sqlite3`. The service creates the database file with owner-only permissions on POSIX systems and creates missing parent directories with restrictive permissions. The default database ceiling is 1 GiB; set `SIRM_AUDIT_MAX_BYTES` to a larger or smaller integer (minimum 65,536 bytes) before startup to change it. A single entry is capped at 4 MiB. At either limit, new requests fail closed rather than silently dropping audit records. For a remote deployment behind an external gateway, put the database on a persistent volume and ensure that only the service account and authorized operators can read it.

## Recorded fields

Each row records:

- monotonically increasing sequence number and UTC timestamp;
- run identifier, operation, outcome, and evidence label when one was issued;
- SHA-256 digest of the canonical request (or raw request bytes when parsing failed);
- SHA-256 digest of the canonical response;
- engine metadata and the server-produced execution trace;
- previous-entry hash and current-entry hash.

Request bodies are **not** stored by default. The request digest is retained so that a separately preserved request can later be matched to the ledger. The response, including result or rejection details, is stored.

To enable request-body capture, start the service with `--store-payloads`. This is an explicit data-retention decision: request bodies may contain confidential or personal information. Restrict the database and its backups accordingly. Do not enable capture until the deployment has a documented data classification and retention policy.

## Integrity model

Entries are appended in a SQLite transaction with `synchronous=FULL`. SQLite triggers reject ordinary row updates and deletes. Each entry hash is SHA-256 over the canonical JSON representation of its complete record, including the preceding entry hash. The first entry uses an all-zero genesis hash. The verifier checks SQLite integrity, sequence continuity, request and response digests where applicable, every entry hash, and every link in the chain.

Normal service startup verifies the entire existing ledger before opening the HTTP listener. If the stored chain is invalid, startup fails closed and the service does not begin accepting requests or append to the damaged history. This full scan is linear in the number of stored records and is reported in health as `integrity: verified_at_startup` with the number of checked entries. The `audit verify` and `audit export` CLI paths use diagnostic open mode so that the operator can obtain the detailed integrity report for a damaged ledger; export still refuses to proceed unless the full verification passes. Startup verification detects damage already present when the service opens the database; it is not a continuous tamper monitor for a process that remains running.

The chain is tamper-evident, not tamper-proof. A filesystem administrator can replace the database, remove triggers, or recompute a new chain. SHA-256 is not a digital signature and does not prove who created an entry. SQLite does not encrypt the database at rest; use encrypted persistent storage and separately protected backups where the deployment's data classification requires it. For stronger operational assurance, periodically export verified ledgers to a separately controlled, access-restricted backup or evidence store.

## Verification and export

Verify the complete ledger:

```bash
sirm-core audit verify --db ~/.local/state/sirm-core/audit.sqlite3
```

Export a verified ledger to a new JSON Lines file:

```bash
sirm-core audit export \
  --db ~/.local/state/sirm-core/audit.sqlite3 \
  --output ./sirm-audit-export.jsonl
```

Export refuses to overwrite an existing file and refuses to export a ledger whose integrity check fails. The export file is created with owner-only permissions on POSIX systems. It contains the response, trace, digests, and chain hashes. Request bodies appear only when capture was enabled.

## Retention and operational limits

Automatic per-entry deletion is intentionally disabled. The SQLite ledger is append-only and its current retention policy is operator-managed; it does not silently discard history. Define retention, backup frequency, storage monitoring, and secure disposal at deployment time. To start a new retention period, stop the service, verify and export the existing ledger, archive it under the approved policy, and configure a new database path. Keep the old database and export together when preserving the historical chain.

The health response reports allocated database size and its configured ceiling. The ledger is local to the service process. It is not exposed through an HTTP endpoint. A remote gateway must not expose the database file or its directory. The service's own network binding remains loopback-only; an external deployment layer, if used, must independently enforce authentication, authorization, TLS, rate limits, and tenant isolation.

## Evidence boundaries

An audit record proves only that the service recorded the stated request digest, response, engine metadata, and trace in a particular ledger chain. It does not prove the truth of user-supplied premises, a theorem beyond the stated verifier calculus, or the correctness of the Python runtime. Exact computation, kernel checking, unsupported outcomes, and rejection remain distinct statuses.


## Verified backup and restore

Create a SQLite-consistent snapshot in a new, owner-only directory:

```bash
sirm-core audit backup \
  --db ~/.local/state/sirm-core/audit.sqlite3 \
  --output-dir /secure/backups/sirm-audit-2026-12-25
```

The command uses SQLite's online backup API, then verifies the copied database's SQLite integrity and complete audit chain before writing the manifest. It refuses to overwrite an existing backup directory. The manifest records the database digest, schema version, entry count, and chain head. By default, the manifest is explicitly unauthenticated.

For an authenticated manifest, create and retain a key file separately from the backup storage. The key must be at least 32 bytes and have owner-only permissions:

```bash
openssl rand -out /secure/keys/sirm-audit-backup.key 32
chmod 600 /secure/keys/sirm-audit-backup.key
sirm-core audit backup \
  --db ~/.local/state/sirm-core/audit.sqlite3 \
  --output-dir /secure/backups/sirm-audit-2026-12-25 \
  --key-file /secure/keys/sirm-audit-backup.key
```

The HMAC-SHA256 manifest tag authenticates the backup manifest for holders of the separate key. It is a shared-key message authentication code, not a public-key signature, external timestamp, or encryption. Never store the key beside the backup. The SQLite contents remain unencrypted; use encrypted storage or the deployment's approved key-management system.

Verify a backup before any restore:

```bash
sirm-core audit verify-backup \
  --backup-dir /secure/backups/sirm-audit-2026-12-25 \
  --key-file /secure/keys/sirm-audit-backup.key
```

Restore only to a new database path; existing files are never overwritten:

```bash
sirm-core audit restore \
  --backup-dir /secure/backups/sirm-audit-2026-12-25 \
  --to /secure/state/audit-restored.sqlite3 \
  --key-file /secure/keys/sirm-audit-backup.key
```

The restore command verifies the manifest and database, restores through SQLite's backup API, then verifies the restored chain before reporting success. These commands do not implement automated scheduling, encryption, remote transfer, archive rotation, deletion, or disaster-recovery orchestration.
