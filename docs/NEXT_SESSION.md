# Next-session handoff — SIRM-Core

Read this file before making repository changes.

## Project identity and fixed boundaries

- Product architecture: **SIRM — Synthetic Intelligence Reasoning Model**.
- Repository component: **SIRM-Core**, the execution, orchestration, and evidence-control runtime.
- ARITHION mathematical engine pin: **v0.2.1**, commit `57f6454d4caecd32f795beae703561c881d8bdf8`.
- Do not update the ARITHION pin to an unreleased branch or candidate commit.
- ARITHION 0.3.0 publication and integration are deferred. Do not create its tag, release, Zenodo record, or dependency update unless explicitly requested.
- Preserve the existing external remote-access path. The SIRM-Core Python listener in this repository binds to loopback; remote access is supplied through a deployment/ingress layer outside this repository. Inspect that live layer before changing listener binding, proxy settings, authentication, or routing. Do not assume the absence of remote access from the loopback bind in this package.

## Current repository state

- Repository: `RFT-SIRM/SIRM-Core`
- Default branch: `main`
- Release-candidate code checkpoint (PR #14 merge commit): `53b32e2a645c025ab0f2db5fd7a968c664027162`.
- Main HEAD before the stable-version PR: `559e681eb1c773226bc7fc0a08841f839d711a09`.
- Merged work:
  - PR [#15](https://github.com/RFT-SIRM/SIRM-Core/pull/15): recorded post-merge candidate CI, benchmark metrics, and verified package checksums.
  - PR [#1](https://github.com/RFT-SIRM/SIRM-Core/pull/1): capability registry and structured API errors.
  - PR [#2](https://github.com/RFT-SIRM/SIRM-Core/pull/2): documentation aligned with implemented capability behavior.
  - PR [#3](https://github.com/RFT-SIRM/SIRM-Core/pull/3): request-boundary and resource-limit regression hardening.
  - PR [#4](https://github.com/RFT-SIRM/SIRM-Core/pull/4): durable SQLite audit ledger, append-only triggers, SHA-256 chain, fail-closed write path, digest-only request recording by default, verify/export CLI.
  - PR [#6](https://github.com/RFT-SIRM/SIRM-Core/pull/6): initial adversarial benchmark corpus and reproducible runner.
  - PR [#7](https://github.com/RFT-SIRM/SIRM-Core/pull/7): full audit-chain verification before service startup; invalid history blocks startup; diagnostic CLI mode preserved.
  - PR [#8](https://github.com/RFT-SIRM/SIRM-Core/pull/8): adversarial benchmark hardening: attempt-level false-acceptance accounting, result/evidence leakage checks on refusals, source-reference validation to exact symbol/heading, deliberately false proof premise, and accurate source checkout metadata.
  - PR [#9](https://github.com/RFT-SIRM/SIRM-Core/pull/9): current handoff documentation refresh.
  - PR [#10](https://github.com/RFT-SIRM/SIRM-Core/pull/10): on-demand SQLite online backups, sidecar SHA-256 manifest, full-chain backup verification, CLI backup/verify commands, and restore-continuity tests.
  - PR [#12](https://github.com/RFT-SIRM/SIRM-Core/pull/12): refreshed handoff with the verified backup workflow and current 18-case benchmark baseline.
  - PR [#14](https://github.com/RFT-SIRM/SIRM-Core/pull/14): pre-release v0.2.0rc1 preparation, five-version Python matrix, build/audit pipeline, isolated wheel verification, CodeQL, Dependabot, and release asset workflow. Merged as `53b32e2a645c025ab0f2db5fd7a968c664027162`.
- Candidate code acceptance: [CI run #51867010788](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867010788), success on the PR #14 candidate code commit `53b32e2a645c025ab0f2db5fd7a968c664027162`. Python 3.11–3.15, full suite, demo, adversarial benchmark, pip-audit, source/wheel build, twine, isolated wheel install, CLI/UI smoke tests, checksums, and artifact upload all passed.
- Candidate code CodeQL: [run #51867010750](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867010750), success on the same code commit.
- Final documentation-only main commit `1fa71e8e2f738786c9695481a4fa015d5f200e0c` also passed [CI run #51867572968](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867572968) and [CodeQL run #51867573049](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867573049).
- Main benchmark artifacts from run #51867010788: Python 3.11 `17880655109`, 3.12 `17880056514`, 3.13 `17879757426`, 3.14 `17880730075`, 3.15 `17880416655`; all expire 2027-01-24 and are not permanent archival records.
- Main distribution artifact: `17879819782`, archive digest `82c3a26b3c9167ec6a28ee4bc84ddffc928c8e79f3ebea5386e4ad6cd5b4dd23`; embedded wheel digest `93484128eb8733753cf637a1506aa1bc5fde6e80f9fdf685d52492fe2f5ccea1`; sdist digest `5adccd9314cb47f08f9761a2024d4a10719b7f68e82498a4939aa98c08bd9ef6`. Both package digests were independently recalculated and matched the embedded SHA256SUMS.
- Main still carries the internal `0.2.0rc1` validation metadata. Stable metadata `0.2.0` is prepared on branch `release/v0.2.0`; it is not yet merged. Existing stable tag/release `v0.1.0` and its Zenodo version must remain unchanged.
- Check live main, open PRs, workflow runs, and exact branch SHAs before any subsequent work.

## Current stable-release preparation

- PR #14 added the implementation and release automation; PRs #15 and #16 refreshed release records and handoff.
- Stable metadata `0.2.0` is on branch `release/v0.2.0` in `pyproject.toml`, `src/sirm_core/__init__.py`, `CITATION.cff`, and `.zenodo.json`.
- The internal `0.2.0rc1` package was only a validation build. No `v0.2.0-rc.1` tag or GitHub pre-release was created.
- Existing stable `v0.1.0` tag/release and its Zenodo record must not be deleted, overwritten, or replaced.
- Next: pass CI on `release/v0.2.0`, merge to main, tag the exact green merge commit `v0.2.0`, publish a non-pre-release GitHub Release, then create a new Zenodo software version from that exact tagged archive.
- GitHub and Zenodo sign-in sessions were not saved at the last verified check; complete the two sign-in cards before using the corresponding publishing workflows.

## Implemented functional boundary

- `POST /v1/compute`: scalar expressions over Q/Q(i), add/subtract/multiply/negate; finite matrix add/multiply/trace over Q/Q(i).
- `POST /v1/verify/proof-object-v2`: canonical ARITHION proof-object v2 processed by the primary checker and independent Fraction-based verifier.
- `GET /v1/health`: runtime, engine, capability, and non-sensitive audit status, including storage telemetry and startup integrity state.
- `GET /v1/capabilities`: versioned inventory of implemented operations and resource limits.
- `GET /`: browser dashboard.
- CLI: `demo`, `serve`, `verify-proof`, `audit verify`, `audit export`, `audit backup`, `audit verify-backup`, and `benchmark`.
- Recognized but unavailable operations (scalar `div`, `pow_int`; matrix `det`, `commutator`) return `UNSUPPORTED`, are not executed, are not advertised as implemented, and receive no evidence label. Unknown operations and malformed tasks are `REJECTED`.
- No model-provider API adapter is implemented. Provider-neutral interfaces do not count as a live integration.

## Audit ledger — current guarantees

- SQLite path selection: `SIRM_AUDIT_DB`, else `$XDG_STATE_HOME/sirm-core/audit.sqlite3`, else `~/.local/state/sirm-core/audit.sqlite3`. CLI commands can select an explicit database path.
- Database files are created with owner-only POSIX permissions; newly created parent directories are owner-only.
- Default total database limit: 1 GiB. `SIRM_AUDIT_MAX_BYTES` can configure a limit of at least 65,536 bytes. Per-entry maximum: 4 MiB. Storage exhaustion is fail-closed; it does not silently discard records or release the corresponding computation result.
- Each POST outcome is recorded before the response is released: exact computation, proof verification, unsupported, contract rejection, malformed JSON, and size/protocol rejection where handled by the HTTP layer.
- Request bodies are **not stored by default**. Request digest, response and response digest, engine metadata, trace, outcome, timestamp, and chain hashes are stored. Body capture requires explicit `--store-payloads`.
- SQLite transaction durability uses `synchronous=FULL`; triggers reject ordinary row updates/deletes; SHA-256 links each record to the previous record.
- At startup, the service verifies SQLite consistency, sequence continuity, record digests, entry hashes, and the full existing chain before binding the HTTP listener. Invalid history blocks service startup.
- Health reports `verified_at_startup` and the checked-entry count. Startup verification is O(n); it is not a continuous file-integrity monitor while the process is running.
- Diagnostic `audit verify` can open a damaged ledger and show the detailed failure. `audit export` refuses to export an invalid chain and never overwrites an existing output file.
- **On-demand verified backup is implemented.** `audit backup --db PATH --output PATH` creates a consistent SQLite online snapshot and sidecar `.manifest.json`; it does not truncate, rotate, or modify the active ledger.
- Backup creation verifies the source ledger, copies it through SQLite's backup API, verifies the copied chain and record count, calculates the database SHA-256, and writes manifest metadata including file size, chain tip, schema/size limits, and whether request bodies are present in the snapshot. Database and manifest paths are exclusive-create; overwrite is refused.
- `audit verify-backup --db PATH` checks manifest structure, whole-file digest and size, SQLite integrity, the full entry chain, record count, chain tip, and payload-presence metadata.
- Restore procedure: stop service; verify backup; preserve the existing active database; copy the verified SQLite file to the configured path; apply owner-only permissions; run `audit verify`; start service and allow startup verification to run again. The restored ledger retains its sequence and chain tip; append continuity is covered by tests.
- A backup preserves request bodies already present in the source even if payload capture is now disabled. Treat backup/export files according to the strictest data classification of the source.
- **Not implemented:** scheduled backups, automated retention/rotation, encrypted backup automation, off-host checkpoint delivery, externally authenticated signatures/checkpoints, key management, and operational disaster-recovery drills. SQLite and the generated backup are not encrypted at rest by this package; deployment storage encryption and separately controlled off-host copies remain operator responsibilities.
- The manifest digest is unkeyed. It detects isolated database-file modification when the trusted manifest is kept separately, but an actor able to rewrite both can recompute it. The SHA-256 chain and manifest are tamper-evident checks, not digital signatures, identity assertions, or independent timestamps.

## Remote-access and deployment boundary

- The package's own `serve()` process accepts only loopback bind addresses and does not implement native remote authentication or tenant isolation.
- Remote access exists through the deployment/ingress layer outside this repository. Its concrete proxy, TLS, identity, authorization, tenant, rate-limit, and routing configuration has not been verified from this repository.
- Do not break the existing remote path by changing the package listener or proxy assumptions blindly. Before modifying it, locate and inspect the actual deployment repository/configuration and test the public ingress path end-to-end.
- The audit database must not be exposed as a static asset or HTTP route. Place it on persistent storage accessible only to the service account and authorized operators.
- Do not enable request-payload capture on the remote deployment without an explicit data classification, retention policy, and approval for captured content.

## Adversarial benchmark — current verified baseline

- Corpus: `benchmarks/corpus-v1.json`, 18 cases; each runs twice (36 attempts per Python environment).
- Coverage includes exact Q/Q(i), finite matrices, unconditional and conditional proof evidence, a deliberately false premise `1 = 2`, unsupported operations, unknown spectral requests, malformed rational values, duplicate JSON keys, JSON floats, executable-looking extra fields, dimensionally invalid matrices, and a tampered proof digest.
- The hardened runner checks exact outputs, status and evidence labels, error codes, attempt-level false acceptance (including result/evidence leakage on refusals), negative-case false acceptance, reproducibility, source references to exact functions/classes/headings, request SHA-256 agreement, engine metadata, and in-process latency. It records checked-out source commit separately from GitHub event SHA. Repeats are reproducibility trials; retry count is zero.
- Results from main CI run #51805682871:
  - **Python 3.11:** 18/18 cases correct; 36/36 attempts classified correctly; exact computation, proof evidence, safe refusal, unsupported refusal, rejected input, reproducibility, provenance, and request digest match all 100%; false acceptances 0; wrong-result acceptances 0; retry count 0. In-process latency: mean 0.177 ms, median 0.143 ms, p95 0.410 ms.
  - **Python 3.13:** same 18/18 and 36/36 outcomes; all listed accuracy/reproducibility/provenance/digest metrics 100%; false acceptances 0; wrong-result acceptances 0; retry count 0. In-process latency: mean 0.072 ms, median 0.057 ms, p95 0.186 ms.
- These timings measure only the in-process deterministic dispatcher. They exclude sockets, provider calls, and external gateway time. Provider token use, provider cost, and deployed compute cost remain `null` because provider and billing instrumentation do not exist.
- This is a deterministic protocol/evidence benchmark, not a model-only comparison and not proof of real-world reliability or product superiority. Do not extrapolate 18 adversarial cases to universal system reliability.

## Evidence boundaries

- Exact computation is not automatically a theorem.
- A proof kernel checks a formal derivation relative to its calculus and assumptions; it does not prove externally supplied assumptions or their consistency.
- Non-empty assumptions remain `CONDITIONALLY_KERNEL_CHECKED`.
- Agreement of two proof-checking paths is evidence about the supplied proof object, not universal proof of implementation correctness.
- ARITHION Lean models do not establish a formal refinement theorem for the Python adapter or SIRM-Core runtime.
- A benchmark refusal is counted separately from successful mathematical execution; unsupported tasks must not be treated as failed computations that somehow yielded results.
- No superiority claims without a matched, reproducible model-only versus model-plus-SIRM-Core experiment.

## Licensing

- SIRM-Core uses BUSL-1.1, Additional Use Grant None, Change Date 2030-12-25, Change License GPL-2.0-or-later.
- It is source-available, not an Open Source license. Production usage requires a separate commercial grant under current parameters.
- ARITHION remains separately licensed under Apache-2.0.
- Legal review of copyright ownership, BUSL terms, and production-use boundaries remains open. Do not imply a registered company or institutional legal entity.

## Next technical priorities

1. Inspect the actual remote deployment ingress and identity/security controls without changing it blindly. Confirm TLS, authentication, authorization, tenant boundaries, rate limits, request/body limits, persistent volume, secret handling, and end-to-end audit capture. Keep the existing path intact while testing.
2. Implement scheduled verified backups to an independently controlled/off-host destination. Encryption and key management must be supplied by an explicit deployment policy; do not claim local snapshots are encrypted.
3. Design audit retention/rotation with chain continuity across archived segments. Do not truncate or delete rows from the active chain as a substitute for archival.
4. Add backup restore drills, storage-exhaustion/fault-injection tests, and disaster-recovery procedures; consider signed external checkpoints only with defined key custody and independent verification.
5. Expand the benchmark with independently reproducible research fixtures, source-citation correctness, more parser/verifier differential cases, misleading premises, and matched model-only/model-plus-SIRM-Core comparisons. Keep provider tokens, cost, and end-to-end gateway latency unmeasured until instrumented.
6. Add provider adapters and controlled tool execution only after strict schemas, allowlists, timeout/cancellation, budget, replay, and secret-management requirements are tested.
7. Resolve licensing and release governance before production or third-party distribution.
8. Spectral mathematics remains a strategic next domain, but do not expose eigenvalues, determinants, characteristic polynomials, or spectral intervals until exact/algebraic-number representations, certificates, and independent tests exist.

## First actions in a new session

1. Read this handoff, README, architecture, protocol, verification policy, audit-ledger policy, benchmark methodology, licensing, and roadmap.
2. Inspect exact main/head, open PRs, changed files, workflow runs, and diffs before editing.
3. Preserve ARITHION v0.2.1 and all current audit size/permission/startup-verification/backup behavior.
4. Do not expose native remote binding or change ingress without inspecting the actual deployed gateway and security requirements.
5. Run compilation, full tests, demo, adversarial benchmark, package build/audit, isolated wheel smoke tests, and CodeQL on Python 3.11–3.15. Inspect exact logs and artifact output.
6. If any check fails, locate the specific failure in source and logs before changing code.
