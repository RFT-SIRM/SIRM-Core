# Next-session handoff — SIRM-Core

Read this file before changing the repository in a new session.

## Project purpose

SIRM-Core is a provider-independent, evidence-gated mathematical reasoning runtime. A model may propose a structured task; SIRM-Core validates it, calls a pinned ARITHION API, and controls the status returned to the caller. A model or user cannot self-assign a verification label.

## Repository state at handoff

- Repository: `RFT-SIRM/SIRM-Core`
- Default branch: `Основной` (the repository was created with this default branch name; do not assume it is `main`).
- First commit: `0f1897b8a52c29c26e4c37ddc67f34af3dcef738` (README bootstrap).
- The implementation tree is being added immediately after that bootstrap. Read the actual current branch head and changed files before acting; update this handoff with the resulting implementation commit and CI run IDs once confirmed.
- ARITHION dependency pin: v0.2.1, commit `57f6454d4caecd32f795beae703561c881d8bdf8`.
- Python support target: 3.11 and 3.13.
- No badges, release tag, Zenodo record, or license file are part of this initial baseline.

## Required first actions

1. Read `README.md`, this file, `docs/roadmap.md`, `docs/architecture.md`, `docs/protocol-v1.md`, and `docs/verification-policy.md`.
2. Inspect the actual branch, commit, tree, and workflow run state. Do not assume a previous session's expected SHA is still HEAD.
3. Confirm that ARITHION remains pinned to the immutable v0.2.1 commit before modifying adapter code.
4. Run `python -m pip install --editable ".[test]"`, `python -m compileall -q src tests`, `python -m pytest -q`, and `python -m sirm_core demo --json`.
5. Inspect all CI jobs and logs for the exact HEAD. Do not call CI green while any job is queued, in progress, skipped unexpectedly, or failed.
6. If a test fails, inspect the failing source, test, and log first. Fix the demonstrated cause only; do not broaden the scope.

## Implemented contract

- `POST /v1/compute`: scalar expressions over Q/Q(i); finite matrix add/multiply/trace over Q/Q(i).
- `POST /v1/verify/proof-object-v2`: canonical proof-object v2 JSON string. Both primary and independent ARITHION verifiers must accept the same bytes.
- `GET /v1/health`: runtime and capability metadata.
- `GET /`: browser dashboard.
- CLI: `python -m sirm_core demo`, `python -m sirm_core serve`, `python -m sirm_core verify-proof PATH`.

## Non-negotiable evidence boundaries

- Exact computation is not a universal theorem.
- The ARITHION v0.2 proof kernel proves derivations only relative to its supplied assumptions.
- Non-empty assumptions mean `CONDITIONALLY_KERNEL_CHECKED`, never unconditional `KERNEL_CHECKED`.
- SHA-256 is an integrity digest, not a signature.
- The Lean models in ARITHION do not formally verify the SIRM-Core Python adapter or runtime.
- Do not claim that GPT/Claude integration exists until a live adapter and conformance tests are merged.
- Do not publish benchmark superiority claims without a versioned corpus, matched baseline, and reproducible run artifacts.
- Do not claim prior research experiments are SIRM-Core field trials unless their original data and test protocol can be independently reproduced.

## Next technical priorities

1. Confirm the first Python 3.11/3.13 CI runs are green and correct any demonstrated issue.
2. Add negative tests for malformed JSON, oversized payloads, shape errors, invalid Gaussian values, and proof-object tampering.
3. Add capability negotiation and optional redacted local audit persistence.
4. Extend benchmark corpus from supplied reproducible research artifacts.
5. Only then add provider adapters behind the existing `ModelProvider` contract.

## Licensing and publication

There is no LICENSE file and no SPDX license declaration yet. Do not add BUSL-1.1, Apache, or another license by assumption. The commercial policy needs an explicit decision and legal review, including treatment of the pinned Apache-2.0 ARITHION dependency. Do not publish v0.1.0 or a DOI until the tag contents, metadata, tests, and license decision are final.

## Working rule

Make source-first changes. Preserve existing names and formats unless the source or an explicit instruction requires otherwise. Never add attribution or provenance text implying that repository content originated from a model or assistant.
