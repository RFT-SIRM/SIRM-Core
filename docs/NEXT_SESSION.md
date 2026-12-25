# Next-session handoff — SIRM-Core

Read this file before changing the repository. Always refresh the live branch, pull-request, and CI state first; commit identifiers in this handoff are historical checkpoints, not a substitute for a live check.

## Project identity

- **SIRM** means **Synthetic Intelligence Reasoning Model**.
- **SIRM-Core** is the execution, orchestration, and evidence-control runtime.
- The runtime combines untrusted model proposals (provider integrations are not yet implemented), strict task contracts, deterministic mathematical execution, proof verification, and an audit ledger.
- ARITHION remains pinned to **v0.2.1**, commit `57f6454d4caecd32f795beae703561c881d8bdf8`. Do not change the pin without a separately approved ARITHION release and matching adapter integration tests.
- Do not create or publish ARITHION v0.3.0 as part of SIRM-Core work unless explicitly instructed.

## Repository state and validation checkpoints

- Repository: `RFT-SIRM/SIRM-Core`; default branch: `main`.
- The last fully reconciled main checkpoint before the benchmark-hardening work was `4e73ae17b8e861b863db049c0cc99bce26f226db`. Refresh `main` before making changes.
- PRs [#1](https://github.com/RFT-SIRM/SIRM-Core/pull/1) through [#6](https://github.com/RFT-SIRM/SIRM-Core/pull/6) cover the capability registry, documentation and boundary tests, persistent audit ledger, audit storage bounds, and the first adversarial benchmark runner. Check their merge state live rather than relying only on this list.
- Main CI after the initial benchmark merge passed on the main checkpoint above (runs [51804014688](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51804014688) and [51803948493](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51803948493)). The exact PR-head benchmark run [51803842874](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51803842874) also passed.
- Audit storage PR #4 and storage-bounds PR #5 were checked separately on their respective heads. Re-run the full matrix on the current HEAD after subsequent changes.
- No SIRM-Core release or Zenodo publication is authorized by this handoff.

## Implemented runtime boundary

- `POST /v1/compute`: exact scalar expressions over Q and Q(i) using add, subtract, multiply, and negate; finite matrix add, multiply, and trace.
- `POST /v1/verify/proof-object-v2`: canonical ARITHION proof-object v2 checked by the primary kernel and the independent Fraction-based verifier.
- `GET /v1/health` and `GET /v1/capabilities`: health metadata and the versioned implemented-capability registry.
- `GET /`: local dashboard.
- CLI: `python -m sirm_core demo`, `serve`, `verify-proof PATH`, `audit verify`, `audit export`, and `benchmark`.
- Recognized but unavailable operations such as scalar division and matrix determinant/commutator return `UNSUPPORTED`; unknown operations and malformed contracts are rejected. Do not represent unavailable operations as implemented.

## Audit storage and operational limits

- The service uses a persistent local SQLite audit database. The path is configured by `SIRM_AUDIT_DB`, `XDG_STATE_HOME`, or the per-user state directory; `--audit-db` can override it.
- Successful, unsupported, malformed, and rejected POST outcomes are recorded before the response is returned. Request bodies are excluded by default; `--store-payloads` explicitly opts into request-payload retention.
- The append-only ledger links records with SHA-256 hashes and supports integrity verification and JSONL export. The chain detects record changes but is not a digital signature, an external timestamp, or protection against a privileged operator replacing the whole database.
- Database growth defaults to a 1 GiB ceiling; individual entries are capped at 4 MiB. `SIRM_AUDIT_MAX_BYTES` configures the database ceiling. Storage exhaustion fails closed: a result is not released without its audit record.
- Retention remains operator-managed. Automated pruning is intentionally absent. Backup, archive rotation, signed external checkpoints, recovery tests, and secure disposal still require a documented policy.
- The package HTTP listener binds to loopback. The deployed system may provide remote access through an external gateway; its actual configuration is not maintained in this repository. Inspect that deployment repository/configuration separately. Do not disable or redefine remote access based solely on the package listener.

## Benchmark and evidence rules

- The deterministic benchmark lives in `benchmarks/corpus-v1.json` and runs with `python -m sirm_core benchmark --corpus benchmarks/corpus-v1.json --repeats 2`.
- The corpus covers exact Q/Q(i) arithmetic, matrices, proof-evidence boundaries, unsupported operations, parser ambiguity, malformed rationals, dimensional mismatch, executable-looking extra fields, invalid proof digests, and misleading premises.
- Keep mathematical correctness, proof-evidence classification, safe refusal, false acceptance, reproducibility, provenance, latency, and cost as separate measures.
- A refusal that carries a result or evidence label is a false acceptance, even when the outer status says `UNSUPPORTED` or `REJECTED`.
- A derivation from an unproved or deliberately false premise must remain conditional. A kernel accepting a proof relative to an assumption does not prove that assumption.
- Corpus references must resolve to the actual named function/class or Markdown heading, not merely to an existing file path.
- Record the actual checked-out Git commit separately from `GITHUB_SHA`, which can represent a synthetic event merge commit in pull-request workflows.
- Benchmark repetitions are reproducibility trials, not retries. Costs and provider tokens must remain explicitly unmeasured until provider and billing instrumentation exist.
- No model-only versus model-plus-SIRM-Core superiority claim is justified until both arms use the same pinned model, prompt, task corpus, and budget with independently established expected outcomes.

## Evidence boundaries

- `EXACT_COMPUTATION` is exact execution within the implemented finite semantics, not a universal mathematical theorem.
- `KERNEL_CHECKED` means the supported proof-object v2 check passed with no assumptions.
- `CONDITIONALLY_KERNEL_CHECKED` means the proof passed relative to a non-empty assumption context. Assumptions are not proved or shown consistent by that result.
- `REJECTED` and `UNSUPPORTED` are not successful computations and must not carry a success evidence label.
- SHA-256 is an integrity digest, not a signature.
- ARITHION's Lean formalizations do not establish formal refinement of the Python ARITHION package or SIRM-Core runtime.

## Licensing

- SIRM-Core uses BUSL-1.1 with Additional Use Grant `None`, Change Date `2030-12-25`, and Change License `GPL-2.0-or-later`. This is source-available, not an Open Source license; production use requires a separate grant under the current terms.
- ARITHION is separately licensed under Apache-2.0.
- Legal review of copyright ownership, the production-use boundary, and commercial terms remains open. Do not describe the SIRM-Core license as open source.

## Required checks before merging code

1. Inspect the exact source files and diff before editing.
2. Confirm the current branch head, target branch, changed paths, and PR state.
3. Run installation, compilation, the complete tests, deterministic demo, and the benchmark on Python 3.11 and 3.13.
4. Inspect every workflow job and log for the exact PR head. Do not call a run green while a job is pending, failed, cancelled, or unexpectedly skipped.
5. Verify failure behaviour, false-acceptance cases, refusal-only outcomes, reproducibility, source references, and the engine/dependency pins.
6. Merge only with an expected-head SHA after the final diff and checks are verified.

## Next technical priorities

1. Matched model-only versus model-plus-SIRM-Core experiments; this requires actual provider adapters, prompt/tool-budget pinning, token/cost accounting, and independent gold outcomes.
2. Add source-citation precision/recall and provenance checks for research-document/data workflows, not only repository fixture references.
3. Define audit backup, archival, retention, signed-checkpoint, and disaster-recovery procedures before production retention automation.
4. Inspect the real external gateway's TLS, authentication, authorization, tenant isolation, rate limits, secret handling, and audit forwarding in its deployment source. This repository alone cannot certify that boundary.
5. Complete a threat model, provider conformance suite, cancellation/timeouts/retry budgets, resource accounting, SBOM/dependency scanning, and load/soak/fault-recovery tests.
6. Resolve legal and licensing review before third-party production use.
