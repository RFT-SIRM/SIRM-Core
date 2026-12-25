# SIRM-Core development roadmap

A milestone is complete only after its implementation and acceptance tests pass on the current repository head.

## M0 — reproducible foundation
- [x] Provider-independent project boundary and pinned ARITHION v0.2.1 dependency.
- [x] Python packaging, CLI, HTTP service, and CI across Python 3.11–3.15; candidate matrix and post-merge main matrix passed.
- [x] Main release-candidate baseline: commit `53b32e2a645c025ab0f2db5fd7a968c664027162`, post-merge CI run [51867010788](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867010788), passed Python 3.11–3.15, compilation, full tests, demo, benchmark, package audit/build, isolated install, and artifacts.
- [x] Post-merge CodeQL run [51867010750](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867010750) completed successfully.
- [x] Candidate sdist/wheel build, `twine check`, isolated wheel installation, dependency audit, and CodeQL analysis pass on PR #14.
- [ ] Exercise the release-published workflow against the actual candidate tag and verify its release asset upload.
- [ ] Required status checks, PR-only main updates, force-push restrictions, and deletion protection. The current main branch was observed without branch protection; the GitHub protection endpoint was inaccessible to the current integration.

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
- [x] Include unconditional/conditional proof cases, a deliberately false premise, tampered digests, and malformed proof-object inputs in the versioned adversarial corpus.

## M3 — visible runtime and audit
- [x] HTTP health, compute, and proof-verification endpoints.
- [x] Browser console backed by the server API.
- [x] Server-produced execution traces.
- [x] CLI demonstration and proof-object file verification.
- [x] Versioned capability registry exposed through `GET /v1/capabilities`; health capability IDs are derived from the same registry.
- [x] Recognized but unimplemented operations return structured `UNSUPPORTED` responses without execution or an evidence label.
- [x] SQLite persistence for successful, unsupported, malformed, and rejected POST outcomes.
- [x] Append-only database triggers and per-entry SHA-256 hash chaining.
- [x] Audit verification and JSONL export commands.
- [x] Request-body capture disabled by default; explicit opt-in for payload retention.
- [x] Fail-closed response behavior when a configured audit write fails.
- [x] Full audit-chain verification before the service opens its HTTP listener; corrupted history blocks startup.
- [x] Diagnostic verify/export mode that can inspect a damaged ledger without bypassing export validation.
- [x] Configurable total database ceiling, fixed per-entry ceiling, and non-sensitive storage telemetry in health.
- [x] On-demand SQLite online backups with sidecar SHA-256 manifests and full-chain verification before restore.
- [x] Restore-path tests verify that a restored database continues the previous sequence and hash chain.
- [ ] Automated retention, archive rotation, external authenticated checkpoints, and encrypted backup automation.

Acceptance: the ledger is checked before service startup, export, and backup; backup snapshots are independently verified before restoration; audit failure does not release the corresponding computation result; configured capacity limits never silently discard records; request payloads are absent unless explicitly enabled.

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
- [x] Versioned deterministic corpus with exact, proof-evidence, unsupported, malformed, and adversarial cases.
- [x] Measure exact-result accuracy, evidence classification, safe refusal, attempt-level false acceptance (including transient result/evidence leakage on refusals), negative-case false-acceptance rate, reproducibility, provenance coverage, request-digest matching, and latency.
- [x] Repeat every case as a reproducibility trial and compare semantic responses while excluding only run IDs, timing values, and event timestamps; report retry count separately.
- [x] Verify that corpus source references resolve to the exact repository function/class or Markdown heading and record the corpus SHA-256, engine pin, environment, checked-out Git commit, GitHub event SHA, and per-case request hashes.
- [x] Run the corpus in Python 3.11/3.13 CI and archive a machine-readable report for each runtime.
- [x] Validate the 18-case adversarial corpus on Python 3.11–3.15 for v0.2.0rc1; each environment reports zero false acceptances and 100% classification/reproducibility/provenance/digest checks.
- [ ] Matched model-only versus model-plus-SIRM-Core experiments using the same model, prompt, task, and budget.
- [ ] External source citation precision/recall, provider token use, monetary cost, and full end-to-end latency after provider and deployment instrumentation exist.
- [ ] Expand with independently reproducible research fixtures, ambiguous instructions, misleading premises, and differential verifier/parser cases.

Acceptance: no superiority claims without matched, reproducible comparisons. Failed, refused, unsupported, and timed-out tasks remain visible in the metrics. Current benchmark numbers characterize only the deterministic in-process protocol path; provider usage and monetary costs are reported as not measured.

## M6 — security and production hardening
- [ ] Threat model for prompt injection, malicious tool calls, proof objects, resource exhaustion, replay, and data leakage.
- [ ] Native remote listener authentication, authorization, tenant isolation, quotas, and ingress controls.
- [x] Local audit database file permissions, payload minimization, startup integrity verification, capacity limits, fail-closed persistence, and manual verified backups/restores.
- [ ] Scheduled backup retention/rotation, encrypted backup automation, externally authenticated checkpoints, and operational disaster-recovery drills.
- [x] CodeQL Python static-analysis workflow passes on the candidate push and pull-request heads.
- [x] pip-audit reports no known vulnerabilities in the candidate's audited installed dependencies.
- [ ] SBOM generation, reproducible-build verification, and signed provenance.
- [ ] Load, soak, fault-injection, and recovery testing.
- [ ] Documented logging, privacy, and retention policy for each deployed environment.

The package listener remains loopback-only. An external remote gateway, when used, is a separate deployment boundary and must be assessed and secured independently.

## M7 — commercial licensing and release governance
- [x] Establish the initial BUSL-1.1 source-available license baseline: Additional Use Grant None; Change Date 2030-12-25; Change License GPL-2.0-or-later.
- [x] Separate the SIRM-Core license from the pinned ARITHION Apache-2.0 dependency and document third-party notices.
- [ ] Obtain legal review of copyright ownership, BUSL parameters, and the production-use boundary before accepting customers.
- [ ] Establish pricing, licensing contact, support boundaries, version lifecycle, and security disclosure process.
- [x] Stable release v0.1.0 published on 2026-12-25.
- [x] Prepare the v0.2.0rc1 pre-release candidate with synchronized package/CFF/Zenodo metadata.
- [x] Add exact tag/package-version validation and automatic sdist/wheel/checksum asset workflow for a published GitHub release.
- [x] Complete candidate CI, build, isolated-install, dependency-audit, and CodeQL acceptance for the v0.2.0rc1 source candidate.
- [ ] Publish GitHub pre-release v0.2.0-rc.1 from the green main commit and verify that the release workflow attaches sdist, wheel, and SHA-256 checksums. GitHub publication is pending the saved repository sign-in session.
- [ ] Promote to stable v0.2.0 only after RC feedback, external deployment/licensing review, branch governance, and a final green main commit.
- [ ] Archive the exact tagged release in Zenodo and verify the resulting DOI metadata.

## M8 — product interface and ecosystem
- [ ] Multi-user UI and run history.
- [ ] Visual expression/matrix construction and result comparison.
- [ ] Provider selection and reasoning policy configuration.
- [ ] Signed capability manifests and controlled plugin registry.
- [ ] MCP server after authentication and authorization are complete.
- [ ] Enterprise deployment and observability.

## Current boundary

The v0.2.0rc1 candidate is merged into `main` at `53b32e2a645c025ab0f2db5fd7a968c664027162` via PR #14. Post-merge CI #51867010788 and CodeQL #51867010750 both passed. The five-version test/benchmark matrix, dependency audit, sdist/wheel build, twine checks, isolated wheel install, and distribution artifact verification are complete. The tag `v0.2.0-rc.1` and GitHub pre-release have not yet been created; the existing stable v0.1.0 tag/release remains unchanged.

The current implementation contains the working M0 foundations, implemented M1–M3 operation sets, persistent local audit ledger, and a deterministic adversarial benchmark runner. The audit ledger records POST outcomes, omits request bodies by default, and provides a verifiable SHA-256 chain; it is not cryptographically immutable or externally signed, and retention remains operator-managed. The 18-case benchmark corpus measures correctness, proof-evidence classification, false acceptance including result/evidence leakage on refused tasks, safe refusal, reproducibility, verified fixture provenance, request-digest matching, and in-process latency. Its versioned cases include a deliberately false premise that must remain conditional. It does not yet measure model comparisons, provider tokens, monetary cost, or remote gateway latency. Provider integrations, native remote-service security, hosted product features, and commercial support remain planned, not implemented in this repository.
