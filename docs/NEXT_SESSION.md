# Next-session handoff — SIRM-Core

Read this file before changing the repository in a new session.

## Project identity

- Product architecture: **SIRM — Synthetic Intelligence Reasoning Model**.
- Repository component: **SIRM-Core**, the execution, orchestration, and evidence-control core.
- "Synthetic" means synthesis of probabilistic model proposals with typed symbolic execution, exact mathematics, proof verification, and auditable evidence. It does not mean this repository contains a newly trained foundation model.
- Mathematical engine: ARITHION v0.2.1, pinned to commit `57f6454d4caecd32f795beae703561c881d8bdf8`.
- Public author record: Evgeny Zaprudnov, ORCID `0009-0007-8052-390X`.
- Do not assert an institutional affiliation or legal organization for RFT-SIRM until its official name and organization identifier are supplied and confirmed.

## Repository state

- Repository: `RFT-SIRM/SIRM-Core`
- Default branch: `main`. Confirm the live repository setting before any branch or release operation.
- Inspect the actual current branch head, changed files, and newest workflow runs before editing.
- The SIRM terminology, citation metadata, licensing baseline, and source headers were validated by GitHub Actions run [#15](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51788007190) on commit `a3887605daf55b9010d207ad4db38d715616b2f7`: Python 3.11 and 3.13 passed 34 tests each, compilation, and the deterministic demo.
- The README-only terminology clarification is commit `8ba0684a44b4b14800d434ad7871079c41bfce6a`. Always inspect the newest workflow run for the current HEAD before a release.
- Do not create a GitHub release or Zenodo DOI until source, licensing, metadata, and CI are confirmed.

## Current functional boundary

- `POST /v1/compute`: scalar expressions over Q/Q(i); finite matrix addition, multiplication, and trace over Q/Q(i).
- `POST /v1/verify/proof-object-v2`: canonical ARITHION proof-object v2 through both the primary checker and independent Fraction-based verifier.
- `GET /v1/health`: runtime and compact capability identifiers.\n- `GET /v1/capabilities`: implemented operations, scalar domains, evidence classes, and resource limits.
- `GET /`: local dashboard.
- CLI: `python -m sirm_core demo`, `python -m sirm_core serve`, and `python -m sirm_core verify-proof PATH`.
- Model-provider adapters are not implemented; only the provider-neutral interface exists.
- Remote deployment, authentication, tenant isolation, audit persistence, and billing are not implemented.\n- The capability registry is implemented on the current development branch; confirm whether PR-01 has merged before treating it as part of `main`.

## Evidence boundaries

- Exact computation is not a universal theorem.
- The ARITHION Q-equality v0.2 kernel checks derivations relative to supplied assumptions; it does not prove assumptions or establish their consistency.
- Non-empty assumptions must remain `CONDITIONALLY_KERNEL_CHECKED`.
- SHA-256 is an integrity digest, not a digital signature.
- ARITHION's Lean formalizations do not prove the SIRM-Core Python adapter or runtime correct.
- Do not claim GPT/Claude integration until live adapters and conformance tests are implemented.
- Do not claim product superiority or SIRM-Core field-trial results without a versioned corpus, matched baselines, and reproducible artifacts.

## Licensing and metadata

- SIRM-Core is configured for BUSL-1.1.
- Parameters: Licensor Evgeny Zaprudnov; Additional Use Grant None; Change Date 2030-12-25; Change License GPL-2.0-or-later.
- BUSL-1.1 is source-available, not an Open Source license. Production use requires a separate commercial grant under the current parameters.
- ARITHION remains separately licensed under Apache-2.0.
- `CITATION.cff` and `.zenodo.json` identify the author through the personal ORCID. No institutional affiliation is asserted.
- ORCID identifies a person, not an organization. If the licensor supplies a separate RFT-SIRM legal entity, ROR/LEI/registry identifier, official affiliation, or commercial contact, update the metadata deliberately.
- Legal review of the license and commercial terms remains open. Do not imply a registered company or a dedicated commercial contact if one has not been supplied.

## First actions in a new session

1. Read README, this handoff, architecture, protocol, verification policy, licensing, third-party notices, and roadmap.
2. Inspect the current branch head and exact diff.
3. Confirm the ARITHION dependency pin before modifying adapter code.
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

1. Expand adversarial tests for expression bounds, malformed JSON, matrix dimensions, Q(i) edge cases, proof-object limits, and parser differential cases.
2. Add capability negotiation and optional redacted local audit persistence with explicit retention.
3. Build a versioned mathematical benchmark corpus from reproducible research artifacts.
4. Implement provider adapters with strict tool allowlists, cancellation, retry budgets, timeouts, secret handling, and cost accounting.
5. Complete the threat model, authentication, authorization, and tenant isolation before remote deployment.
6. Finalize organization metadata and the commercial licensing contact when supplied by the licensor.
