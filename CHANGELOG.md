# Changelog

All notable changes to SIRM-Core are documented here. Version numbers follow PEP 440; GitHub release tags use a leading `v`.

## 0.2.0rc1 — 2026-12-26 (pre-release candidate)

This is a pre-release candidate for the next minor version. It is not the stable 0.2.0 release.

### Added
- Versioned capability registry and `GET /v1/capabilities`, with structured errors for recognized but unavailable operations.
- Persistent SQLite audit ledger recording successful, unsupported, malformed, and rejected request outcomes.
- SHA-256 hash chaining, append-only row guards, full-chain verification at service startup, and diagnostic audit verification/export commands.
- Fail-closed response handling when a configured audit record cannot be persisted.
- Configurable audit database capacity and per-entry bounds; request-body capture remains disabled by default.
- Verified SQLite online backups with sidecar manifests, backup verification, and tested restore continuity.
- An 18-case adversarial benchmark corpus with attempt-level false-acceptance checks, result/evidence leakage checks, contradictory-premise coverage, provenance validation, and reproducibility measurements.
- CI coverage for Python 3.11–3.15, package build validation, isolated wheel smoke tests, and dependency vulnerability auditing.
- A release workflow that checks the Git tag against package metadata and attaches source/wheel distributions with SHA-256 checksums.

### Changed
- Release metadata is synchronized at `0.2.0rc1` across the package, citation file, and archive metadata.
- Loopback-only binding errors no longer refer to the initial 0.1 release; the security boundary itself is unchanged.
- Release and installation guidance now distinguishes the package listener from any external deployment ingress.

### Unchanged
- ARITHION remains pinned to v0.2.1 at commit `57f6454d4caecd32f795beae703561c881d8bdf8`.
- The mathematical API remains exact scalar operations over Q/Q(i) and finite matrix add/multiply/trace.
- No model-provider adapter or native remote authentication/tenant isolation is introduced.
- SIRM-Core remains under BUSL-1.1 with Additional Use Grant None; ARITHION remains separately under Apache-2.0.

### Known limitations
- Automated audit retention/rotation, encrypted backup automation, off-host checkpoints, and operational disaster-recovery drills remain outside this candidate.
- The local audit SHA-256 chain and backup manifest are tamper-evident checks, not signatures or independent timestamps.
- Benchmark measurements cover the deterministic in-process protocol path, not model-only comparisons, provider token/cost, or external gateway latency.
- The external remote ingress is deployed outside this repository and has not been verified by this code audit.
- Production use under current BUSL-1.1 parameters requires a separate written grant.

## 0.1.0 — 2026-12-25

Initial public software release.

- Exact rational and Gaussian-rational scalar computation over Q and Q(i).
- Finite matrix addition, multiplication, and trace.
- Strict typed task validation and bounded execution.
- Dual verification of ARITHION proof-object v2.
- Explicit evidence classification, execution traces, local HTTP API, dashboard, and CLI.
- ARITHION v0.2.1 pinned separately under Apache-2.0.
