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
- Last fully reconciled main checkpoint before benchmark-hardening PR #8: `0594686eac129f73a72c409ae244358283368cc5`
- Merged work:
  - PR [#1](https://github.com/RFT-SIRM/SIRM-Core/pull/1): capability registry and structured API errors.
  - PR [#2](https://github.com/RFT-SIRM/SIRM-Core/pull/2): documentation aligned with implemented capability behavior.
  - PR [#3](https://github.com/RFT-SIRM/SIRM-Core/pull/3): request-boundary and resource-limit regression hardening.
  - PR [#4](https://github.com/RFT-SIRM/SIRM-Core/pull/4): durable SQLite audit ledger, append-only triggers, SHA-256 chain, fail-closed write path, digest-only request recording by default, verify/export CLI.
  - PR [#6](https://github.com/RFT-SIRM/SIRM-Core/pull/6): 17-case adversarial benchmark corpus, runner, metrics, CI execution, and benchmark artifacts.
  - PR [#7](https://github.com/RFT-SIRM/SIRM-Core/pull/7): verify the complete existing audit chain before service startup; refuse startup on invalid history; preserve diagnostic CLI mode.
  - PR [#8](https://github.com/RFT-SIRM/SIRM-Core/pull/8): strengthen false-acceptance accounting, validate source references down to symbol/heading, add a deliberately false proof premise, and report the actual checkout commit separately from the GitHub event SHA.
- PR #7 post-merge CI [run #51804402828](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51804402828) passed on Python 3.11 and 3.13, including compile, full tests, demo, benchmark, and artifact upload. That run used the pre-hardening 17-case benchmark.
- Handoff-refresh main CI [run #51804601568](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51804601568) passed on commit `0594686eac129f73a72c409ae244358283368cc5`; it also predates the 18-case benchmark correction.
- Artifacts `17855816870` and `17856281117` contain the earlier 17-case report and are not the corrected benchmark baseline. Use new artifacts from the 18-case PR #8 head and its post-merge run.
- Check live main, open PRs, workflow runs, and exact branch SHAs before any subsequent work.

## Implemented functional boundary

- `POST /v1/compute`: scalar expressions over Q/Q(i), add/subtract/multiply/negate; finite matrix add/multiply/trace over Q/Q(i).
- `POST /v1/verify/proof-object-v2`: canonical ARITHION proof-object v2 processed by the primary checker and the independent Fraction-based verifier.
- `GET /v1/health`: runtime, engine, capability, and non-sensitive audit status, including storage telemetry and startup integrity state.
- `GET /v1/capabilities`: versioned inventory of implemented operations and resource limits.
- `GET /`: browser dashboard.
- CLI: `demo`, `serve`, `verify-proof`, `audit verify`, `audit export`, and `benchmark`.
- Recognized but unavailable operations (scalar `div`, `pow_int`; matrix `det`, `commutator`) return `UNSUPPORTED`, are not executed, are not advertised as implemented, and receive no evidence label. Unknown operations and malformed tasks are `REJECTED`.
- No model-provider API adapter is implemented. Provider-neutral interfaces do not count as a live integration.

## Audit ledger — current guarantees and limitations

- SQLite is stored at `SIRM_AUDIT_DB`, else `$XDG_STATE_HOME/sirm-core/audit.sqlite3`, else `~/.local/state/sirm-core/audit.sqlite3`. The CLI can choose another database path.
- Database files are created with owner-only POSIX permissions; newly created parent directories are owner-only.
- Default total database limit: 1 GiB. `SIRM_AUDIT_MAX_BYTES` can configure a limit of at least 65,536 bytes. Per-entry maximum: 4 MiB. Storage exhaustion is fail-closed; it does not silently discard records or release a computed result.
- Each POST outcome is recorded before the response is released: exact computation, proof verification, unsupported, contract rejection, malformed JSON, and size/protocol rejection where handled by the HTTP layer.
- Request bodies are **not stored by default**. Request digest, response, engine metadata, trace, outcome, timestamp, and hash-chain fields are stored. Body capture requires explicit `--store-payloads`.
- SQLite transaction durability uses `synchronous=FULL`; triggers reject ordinary row updates/deletes; SHA-256 links each record to the previous record.
- At startup, the service verifies SQLite consistency, sequence continuity, record digests, entry hashes, and the full existing chain before binding the HTTP listener. Invalid history blocks service startup.
- Health reports `verified_at_startup` and the checked-entry count. Startup verification is O(n) and is not a continuous file-integrity monitor while the process is running.
- Diagnostic `audit verify` can open a damaged ledger and show the detailed failure. `audit export` refuses to export an invalid chain and never overwrites an existing output file.
- Verified SQLite backup/restore is available through `sirm-core audit backup`, `verify-backup`, and `restore`. The manifest records a database digest, chain head, and entry count; optional HMAC-SHA256 authenticates the manifest with a separately held private key. HMAC is not a public-key signature, timestamp, or encryption.
- **Not implemented:** automated retention/rotation, encrypted backup automation, remote transfer, external signing, key rotation/KMS integration, and disaster-recovery exercises. SQLite is not encrypted at rest by this package; use appropriately encrypted persistent storage and separately controlled backups in deployment.
- The SHA-256 chain is tamper-evident, not cryptographically immutable. It is not a digital signature, identity assertion, or independent timestamp.

## Remote-access and deployment boundary

- The package's own `serve()` process accepts only loopback bind addresses and does not implement native remote authentication or tenant isolation.
- Remote access exists through the deployment/ingress layer outside this repository. Its concrete proxy, TLS, identity, authorization, tenant, rate-limit, and routing configuration has not been verified from this repository.
- Do not break the existing remote path by changing the package listener or proxy assumptions blindly. Before modifying it, locate and inspect the actual deployment repository/configuration and test the public ingress path end-to-end.
- The audit database must not be exposed as a static asset or HTTP route. Place it on persistent storage accessible only to the service account and authorized operators.
- Do not enable request-payload capture on the remote deployment without an explicit data classification, retention policy, and approval for captured content.

## Adversarial benchmark — current result and limits

- Corpus: `benchmarks/corpus-v1.json`, 18 cases; each runs twice (36 attempts per Python environment).
- Coverage includes exact Q/Q(i), matrices, unconditional and conditional proof evidence, a deliberately false premise `1 = 2`, unsupported operations, unknown spectral requests, malformed rational values, duplicate JSON keys, JSON floats, executable-looking extra fields, dimensional mismatch, and tampered proof digest.
- The hardened runner checks expected result/status/error/evidence, attempt-level false acceptance including transient leaked result/evidence on refusals, a correctly scoped negative-case false-acceptance rate, repeatability, source references to exact functions/classes/headings, request SHA-256 agreement, engine metadata, and in-process latency. It records the actual checked-out Git commit separately from `GITHUB_SHA`; repetitions are not retries.
- The 17-case report from run #51804402828 is historical and does not validate the corrected false-acceptance logic or 18th contradictory-premise case. Establish a new baseline only from completed CI artifacts generated by the exact hardened PR #8 or later main SHA; do not carry forward the old latency figures as measurements of the corrected suite.
- Latency excludes sockets, provider calls, and the external gateway. Provider token use, provider cost, and deployed compute cost remain `null` because provider and billing instrumentation are not implemented.
- These are deterministic protocol/evidence tests, not model comparison and not proof of real-world system reliability or product superiority.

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

1. Verify the actual remote deployment ingress and identity/security controls, without changing it blindly. Confirm TLS, authentication, authorization, tenant boundaries, rate limits, request/body limits, persistent volume, backups, and secret handling; exercise the real external path end-to-end.
2. Design safe audit retention and rotation. Preserve chain continuity across archived segments; never implement simple truncation or deletion that silently breaks the evidence history.
3. Complete disaster-recovery exercises, automated encrypted backup scheduling, remote transfer, external checkpoint signing, key rotation, and restore testing on the actual deployment volumes.
4. Expand the benchmark with independent research fixtures, more parser/verifier differential cases, misleading premises, and matched model-only/model-plus-SIRM-Core comparisons. Keep provider tokens, cost, and end-to-end gateway latency marked unmeasured until instrumented.
5. Add provider adapters and controlled tool execution only after strict schemas, allowlists, timeout/cancellation, budget, replay, and secret-management requirements are tested.
6. Resolve licensing and release governance before production or third-party distribution.
7. Spectral mathematics remains a strategic next domain, but do not expose eigenvalues, determinants, characteristic polynomials, or spectral intervals until exact/algebraic-number representations, certificates, and independent tests exist.

## First actions in a new session

1. Read this handoff, README, architecture, protocol, verification policy, audit-ledger policy, benchmark methodology, licensing, and roadmap.
2. Inspect exact main/head, PRs, changed files, workflow runs, and diffs before editing.
3. Preserve ARITHION v0.2.1 and all current audit size/permission/startup-verification behavior.
4. Do not expose native remote binding or change ingress without inspecting the actual deployed gateway and security requirements.
5. Run compilation, the full test suite, demo, and adversarial benchmark on Python 3.11 and 3.13. Inspect exact logs and artifact output.
6. If any check fails, locate the specific failure in source and logs before changing code.
