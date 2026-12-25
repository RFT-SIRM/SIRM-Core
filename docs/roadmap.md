# SIRM-Core development roadmap

A milestone is complete only after its implementation and acceptance tests pass on the current repository head.

## M0 — reproducible foundation
- [x] Provider-independent project boundary and pinned ARITHION v0.2.1 dependency.
- [x] Python packaging, CLI, local HTTP service, and Python 3.11/3.13 CI.
- [x] CI acceptance: run #13 passed compilation, 29 tests per Python runtime, and the deterministic demo.
- [ ] Branch protection and release workflow.

## M1 — exact mathematical execution
- [x] Canonical exact rational encodings over Q and Q(i).
- [x] Scalar expression operations: add, subtract, multiply, negate.
- [x] Finite matrix add, multiply, and trace over Q and Q(i).
- [x] ARITHION type inference before evaluation.
- [x] Bounded request size, expression depth/node count, matrix dimensions, and exact result normalization.
- [ ] Extend the API only where ARITHION has a matching public API and explicit tests.

## M2 — proof-carrying evidence
- [x] Primary proof-object v2 decoder and Q-equality kernel.
- [x] Independent Fraction-based verification of the same bytes.
- [x] Reject verifier disagreement.
- [x] Preserve assumption context and distinguish unconditional from conditional results.
- [ ] Grow adversarial and cross-version proof-object test corpus.

## M3 — visible local runtime
- [x] HTTP health, compute, and proof-verification endpoints.
- [x] Browser console backed by the server API.
- [x] Server-produced execution traces.
- [x] CLI demonstration and proof-object file verification.
- [ ] Capability negotiation and optional redacted local audit persistence.

## M4 — model-provider adapters and controlled tool loop
- [x] Provider-neutral request/response/tool-call contract.
- [ ] OpenAI Responses API adapter.
- [ ] Anthropic Messages API adapter.
- [ ] Local-model adapter.
- [ ] Tool allowlist, strict argument schemas, timeouts, cancellation, retry budgets, and cost accounting.
- [ ] Replayable model-independent run records.

Acceptance: provider adapters pass the same conformance suite; model-generated tool calls remain proposals; all execution and evidence labels stay inside SIRM-Core.

## M5 — benchmarks and field testing
- [x] Evidence reporting requirements and immutable engine pin.
- [ ] Versioned corpus based on reproducible mathematical tasks and research artifacts.
- [ ] Matched model-only versus model-plus-SIRM-Core experiments.
- [ ] Measure correctness, false acceptance, refusal quality, latency, token use, and total cost.
- [ ] Include negative, ambiguous, unsupported, and adversarial tasks.
- [ ] Publish raw task hashes, harness version, environment, and full artifacts.

Acceptance: no superiority claims without reproducible comparisons. Failed and refused cases remain visible in the metrics.

## M6 — security and production hardening
- [ ] Threat model for prompt injection, malicious tool calls, proof objects, resource exhaustion, replay, and data leakage.
- [ ] Authentication, authorization, tenant isolation, quotas, and remote access controls.
- [ ] SBOM, dependency scanning, vulnerability scanning, and reproducible builds.
- [ ] Load, soak, fault-injection, and recovery testing.
- [ ] Logging, privacy, and retention policy.

Remote deployment remains disabled until these controls are implemented.

## M7 — commercial licensing and release governance
- [x] Establish the initial BUSL-1.1 source-available license baseline: Additional Use Grant None; Change Date 2030-12-25; Change License GPL-2.0-or-later.
- [x] Separate the SIRM-Core license from the pinned ARITHION Apache-2.0 dependency and document third-party notices.
- [ ] Obtain legal review of copyright ownership, BUSL parameters, and the production-use boundary before accepting customers.
- [ ] Confirm a dedicated licensing contact and, if applicable, RFT-SIRM legal entity and organization identifier.
- [ ] Establish pricing, support boundaries, version lifecycle, and security disclosure process.
- [ ] Release v0.1.0 only after M0–M3 acceptance and green CI.
- [ ] Archive the exact tagged release in Zenodo and verify the resulting DOI metadata.

## M8 — product interface and ecosystem
- [ ] Multi-user UI and run history.
- [ ] Visual expression/matrix construction and result comparison.
- [ ] Provider selection and reasoning policy configuration.
- [ ] Signed capability manifests and controlled plugin registry.
- [ ] MCP server after authentication and authorization are complete.
- [ ] Enterprise deployment and observability.

## Current boundary

The current implementation contains the working M0 foundations and the implemented M1–M3 operation sets. Provider integrations, benchmark claims, remote production security, hosted product features, and a commercial support operation remain planned, not implemented.
