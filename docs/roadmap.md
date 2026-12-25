# SIRM-Core development roadmap

This roadmap is the authoritative stage plan. A checkbox is completed only after its implementation and acceptance criteria have been verified on the repository's current commit.

## M0 — repository and reproducible foundation

- [x] Establish the provider-independent project boundary and pin ARITHION v0.2.1 by immutable commit.
- [x] Add Python packaging, CLI entry point, local service, and CI definitions for Python 3.11 and 3.13.
- [x] Confirm GitHub Actions run [#11](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51786305721) passes on Python 3.11 and 3.13: compilation, 29 tests per runtime, and deterministic demonstration.
- [ ] Add protected-branch policy and release workflow after the first stable baseline.

**Acceptance:** a clean runner installs the pinned dependency, compiles the package, runs all tests, and completes the deterministic demo on both Python versions.

## M1 — exact mathematical execution bridge

- [x] Strict rational encodings over Q and Q(i).
- [x] Exact scalar expression fragment: add, subtract, multiply, negate.
- [x] Exact finite matrix addition, multiplication, and trace over Q and Q(i).
- [x] Type inference before every expression evaluation.
- [x] Matrix shape and request resource limits.
- [x] Exact result normalization and request hash.
- [ ] Expand validated operations only when a matching ARITHION API and explicit specification exist.

**Acceptance:** tests compare every result with independently stated exact expectations; no Python float is accepted; incompatible dimensions and malformed rationals are rejected.

## M2 — proof-carrying evidence boundary

- [x] Decode proof-object v2 through the ARITHION primary checker/kernel.
- [x] Verify the same bytes through the independent Fraction-based verifier.
- [x] Reject verifier disagreement.
- [x] Preserve kernel ID, digest, variable count, and assumption count.
- [x] Distinguish unconditional and conditional kernel-checked results.
- [ ] Add adversarial corpus growth, fuzzing, and cross-version compatibility fixtures.

**Acceptance:** valid unconditional and conditional proofs receive distinct labels; malformed or modified documents are rejected; assumptions are never silently discharged.

## M3 — visible local runtime

- [x] HTTP health, compute, and proof-verification endpoints.
- [x] Browser console backed by the same server endpoints.
- [x] Server-produced trace events for accepted and rejected tasks.
- [x] CLI deterministic demonstration and proof-object file verification.
- [ ] Persist optional, redacted local audit records with an explicit retention policy.
- [ ] Add a machine-readable capability-negotiation endpoint.

**Acceptance:** browser, CLI, and HTTP client produce the same runtime result; no browser-side simulation is used; server binds to loopback by default.

## M4 — model-provider adapters and controlled tool loop

- [x] Define a provider-neutral request/response/tool-call contract.
- [ ] Implement OpenAI Responses API adapter.
- [ ] Implement Anthropic Messages API adapter.
- [ ] Add a tool-call allowlist and strict argument schemas.
- [ ] Keep tool execution inside SIRM-Core; a provider may propose but never execute or certify a tool result.
- [ ] Add cancellation, retry budgets, timeouts, token/cost accounting, and secret handling.
- [ ] Add model-independent conversation state and replayable run records.

**Acceptance:** provider adapters pass the same conformance suite; malformed model tool calls are rejected; a model cannot assign evidence labels or bypass the verification path. Live provider tests use user-supplied secrets and are not required for the offline mathematical CI suite.

## M5 — benchmark and field-test program

- [x] Define evidence reporting requirements and immutable engine pin.
- [ ] Build a versioned task corpus from the user's supplied research and prior reproducible experiments.
- [ ] Add model-only versus model-plus-SIRM-Core protocols with identical prompts and task sets.
- [ ] Measure correctness, false acceptance, valid refusal, latency, token cost, and total cost.
- [ ] Include negative, ambiguous, unsupported, and adversarial tasks.
- [ ] Publish raw task hashes, harness version, environment, and full result artifacts.
- [ ] Separate previously performed research experiments from new SIRM-Core product evaluation unless the original data and protocol are available.

**Acceptance:** no superiority claim without a reproducible comparison. Failed, unsupported, and refused tasks remain in the denominator and are reported separately.

## M6 — security and production hardening

- [ ] Threat model for prompt injection, malformed tool calls, resource exhaustion, malicious proof objects, replay, and data leakage.
- [ ] Authentication and authorization for remote use.
- [ ] Per-tenant quotas, concurrency limits, request cancellation, and audit isolation.
- [ ] Dependency/SBOM policy, vulnerability scanning, secret scanning, and reproducible builds.
- [ ] Load, soak, fault-injection, and recovery testing.
- [ ] Review logging and privacy/retention policies.

**Acceptance:** remote deployment is disabled until authentication, network policy, quotas, and operational monitoring are implemented and tested.

## M7 — commercial packaging and release governance

- [ ] Select and legally review the project license and any Additional Use Grant.
- [ ] Decide the policy for hosted service, internal enterprise use, OEM integration, redistribution, and contributions.
- [ ] Establish pricing, support boundaries, version lifecycle, and security disclosure process.
- [ ] Prepare installation, operations, API, and migration documentation.
- [ ] Cut v0.1.0 only after M0–M3 acceptance and green CI.
- [ ] Publish archival metadata and DOI only for the exact tagged commit.

**Acceptance:** the published license matches the intended commercial restrictions, all third-party dependencies and their licenses are documented, and the release artifact reproduces from the tag.

## M8 — product interface and ecosystem

- [ ] Multi-user web UI and run history.
- [ ] Visual expression/matrix construction and result comparison.
- [ ] Model/provider selection and policy configuration.
- [ ] Plugin/tool registry with signed capability manifests.
- [ ] MCP server after authentication, authorization, and tool policy are complete.
- [ ] Enterprise deployment and observability options.

**Acceptance:** every visual status maps to a machine-verifiable runtime outcome; no decorative "verified" indicator exists without a corresponding verifier result.

## Current release boundary

The initial repository baseline implements M0 foundations and the core operation sets in M1–M3. Model-provider integrations, benchmark claims, remote production security, commercial licensing, and user-facing hosted product features remain planned, not implemented.
