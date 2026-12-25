# Next-session handoff — SIRM-Core

Read this file before changing the repository in a new session.

## Project identity

- Product architecture: **SIRM — Synthetic Intelligence Reasoning Model**.
- Repository component: **SIRM-Core**, the execution, orchestration, and evidence-control core.
- "Synthetic" means synthesis of probabilistic model proposals with typed symbolic execution, exact mathematics, proof verification, and auditable evidence. It does not mean this repository contains a newly trained foundation model.
- Mathematical engine: ARITHION v0.2.1, pinned to commit `57f6454d4caecd32f795beae703561c881d8bdf8`.
- Public author record: Evgeny Zaprudnov, ORCID `0009-0007-8052-390X`.

## Repository state

- Repository: `RFT-SIRM/SIRM-Core`
- Default branch: `main`. Confirm the live repository setting before any branch or release operation.
- Main HEAD at this handoff: `61bac20f3b435d2d593fe415ea7f3f13b885b04f`.
- PR [#1](https://github.com/RFT-SIRM/SIRM-Core/pull/1), "Add capability registry and structured API errors", is merged into `main`.
- GitHub Actions run [51796420658](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51796420658) for this main commit completed successfully. Both Python 3.11 and Python 3.13 jobs passed dependency installation, compilation, the test suite, and the deterministic demo.
- No open pull requests were present when this handoff was written. Recheck the live state before starting work.
- Do not create a GitHub release or Zenodo DOI until source, licensing, metadata, and CI are confirmed.

## Current functional boundary

- `POST /v1/compute`: exact scalar expressions over Q/Q(i) using add, subtract, multiply, and negate; finite matrix add, multiply, and trace over Q/Q(i).
- `POST /v1/verify/proof-object-v2`: canonical ARITHION proof-object v2 through both the primary checker and independent Fraction-based verifier.
- `GET /v1/health`: runtime metadata and compact capability identifiers from the capability registry.
- `GET /v1/capabilities`: versioned capability document with engine metadata, implemented operations, evidence classes, verification paths, input/output contract summaries, and resource limits.
- `GET /`: local dashboard.
- CLI: `python -m sirm_core demo`, `python -m sirm_core serve`, and `python -m sirm_core verify-proof PATH`.
- The registry exposes nine capability records: scalar add/subtract/multiply/negate for Q and Q(i); matrix add/multiply/trace for Q and Q(i); and proof-object v2 dual verification.
- The adapter recognizes scalar `div` and `pow_int`, and matrix `det` and `commutator`, as unavailable. Valid requests for these operations return `UNSUPPORTED` with `CAPABILITY_UNAVAILABLE`; they are not executed, not advertised as implemented, and receive no evidence label. Unknown operation names and malformed tasks remain `REJECTED`.
- Model-provider adapters are not implemented; only the provider-neutral interface exists.
- Remote deployment, authentication, authorization, tenant isolation, quotas, audit persistence, and billing are not implemented.

## Evidence boundaries

- Exact computation is not a universal theorem.
- The ARITHION Q-equality v0.2 kernel checks derivations relative to supplied assumptions; it does not prove assumptions or establish their consistency.
- Non-empty assumptions must remain `CONDITIONALLY_KERNEL_CHECKED`.
- SHA-256 is an integrity digest, not a digital signature.
- ARITHION's Lean formalizations do not prove the SIRM-Core Python adapter or runtime correct.
- Do not claim live model-provider integration until adapters and conformance tests are implemented.
- Do not claim product superiority or field-trial results without a versioned corpus, matched baselines, and reproducible artifacts.

## Licensing and metadata

- SIRM-Core is configured for BUSL-1.1.
- Parameters: Licensor Evgeny Zaprudnov; Additional Use Grant None; Change Date 2030-12-25; Change License GPL-2.0-or-later.
- BUSL-1.1 is source-available, not an Open Source license. Production use requires a separate commercial grant under the current parameters.
- ARITHION remains separately licensed under Apache-2.0.
- `CITATION.cff` and `.zenodo.json` identify the author through the personal ORCID. No institutional affiliation is asserted.
- Legal review of the license and commercial terms remains open. Do not imply a registered company, organization-level identifier, or dedicated licensing contact unless one has been formally designated.

## First actions in a new session

1. Read README, this handoff, architecture, protocol, verification policy, licensing, third-party notices, and roadmap.
2. Inspect the current branch head, working diff, open pull requests, and newest workflow runs.
3. Confirm the ARITHION dependency pin before modifying adapter code. Keep the current v0.2.1 pin until a tagged ARITHION release is deliberately selected and the adapter has matching integration tests.
4. Run:
   ```bash
   python -m pip install --editable ".[test]"
   python -m compileall -q src tests
   python -m pytest -q
   python -m sirm_core demo --json
   ```
5. Inspect every CI job and log for the exact HEAD. Do not call the workflow green while any job is pending, failed, skipped unexpectedly, or running.
6. If a check fails, inspect the source, test, and log before changing code.

## Next technical priorities

1. Expand adversarial tests for expression depth/node limits, malformed JSON, matrix dimensions, Q(i) edge cases, proof-object size/structure limits, and parser differential cases.
2. Consider redacted local audit persistence only with explicit field selection, retention semantics, and tests; remote persistence remains out of scope.
3. Extend the ARITHION adapter only after an explicitly selected tagged dependency provides the required public API; add contract, runtime, error, and capability tests together.
4. Build a versioned mathematical benchmark corpus from reproducible tasks and research artifacts.
5. Implement provider adapters with strict tool allowlists, cancellation, retry budgets, timeouts, secret handling, and cost accounting.
6. Complete the threat model, authentication, authorization, and tenant isolation before remote deployment.
