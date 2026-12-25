<h1 align="center">SIRM-Core</h1>

<p align="center">
  <sub>SIRM — SYNTHETIC INTELLIGENCE REASONING MODEL</sub>
</p>

<p align="center">
  <a href="src/sirm_core/arithion_adapter.py"><img src="docs/badges/exact-scalars.svg" width="151" height="31" alt="Exact rational and Gaussian-rational arithmetic over Q and Q(i)"></a>&nbsp;&nbsp;
  <a href="src/sirm_core/arithion_adapter.py"><img src="docs/badges/typed-execution.svg" width="151" height="31" alt="Type inference before exact evaluation"></a>&nbsp;&nbsp;
  <a href="src/sirm_core/arithion_adapter.py"><img src="docs/badges/finite-matrices.svg" width="151" height="31" alt="Exact finite matrix addition, multiplication, and trace"></a>&nbsp;&nbsp;
  <a href="src/sirm_core/arithion_adapter.py"><img src="docs/badges/proof-object-v2.svg" width="151" height="31" alt="Canonical ARITHION proof-object version 2"></a>&nbsp;&nbsp;
  <a href="tests/test_proof_verification.py"><img src="docs/badges/dual-verification.svg" width="151" height="31" alt="Primary and independent proof-object verification"></a>
</p>

<p align="center">
  <a href="docs/verification-policy.md"><img src="docs/badges/evidence-control.svg" width="151" height="31" alt="Explicit exact, checked, conditional, and rejected evidence labels"></a>&nbsp;&nbsp;
  <a href="docs/audit-ledger.md"><img src="docs/badges/execution-trace.svg" width="151" height="31" alt="Persistent hash-chained audit ledger and integrity verification"></a>&nbsp;&nbsp;
  <a href="src/sirm_core/server.py"><img src="docs/badges/local-api.svg" width="151" height="31" alt="Loopback HTTP API and local browser dashboard"></a>&nbsp;&nbsp;
  <a href=".github/workflows/ci.yml"><img src="docs/badges/python-ci.svg" width="151" height="31" alt="Continuous integration on Python 3.11 through 3.15"></a>&nbsp;&nbsp;
  <a href="LICENSE"><img src="docs/badges/license-busl.svg" width="151" height="31" alt="Business Source License 1.1, source-available and not open source"></a>
</p>

<p align="center">
  <strong>EXACT MATHEMATICAL EXECUTION / EXPLICIT EVIDENCE / AUDITABLE REASONING</strong>
</p>

SIRM stands for **Synthetic Intelligence Reasoning Model**. Here, *synthetic* means the deliberate synthesis of complementary methods: probabilistic model reasoning, typed symbolic computation, exact mathematics, proof checking, independent verification, and auditable evidence records.

SIRM-Core is part of the [RFT-SIRM research programme](https://github.com/RFT-SIRM): RFT denotes **Resonant Field Theory**, while SIRM denotes **Synthetic Intelligence Reasoning Model**.

SIRM is not a claim that a new foundation model has been trained, nor that a language model can be made infallible. **SIRM-Core is the execution and control core of that architecture.** It is designed to work with different model providers without making any provider the authority on mathematical correctness.

A model may propose an interpretation, plan, formula, or tool call. The runtime validates the structured request; deterministic engines perform supported operations; independent verifiers check supported proof artifacts; and the system reports exactly what was and was not established.

## Why SIRM is built around ARITHION

[ARITHION](https://github.com/RFT-SIRM/ARITHION) is the mathematical execution foundation of SIRM-Core. It provides a typed mathematical-computing environment with exact arithmetic and explicitly structured mathematical objects.

SIRM-Core does not recreate that engine. It connects to a pinned ARITHION release and uses its public interfaces as the deterministic mathematical layer.

The current bridge uses:

- exact scalar arithmetic over Q and Q(i);
- typed scalar expressions with type inference before evaluation;
- finite exact matrix addition, multiplication, and trace;
- canonical rational encodings and bounded task contracts;
- ARITHION proof-object v2, checked by both the primary Q-equality kernel and an independent Fraction-based verifier.

The language model is useful for interpretation and proposing a path. ARITHION supplies explicit executable mathematical semantics for the supported fragment. SIRM-Core binds those roles together without confusing a generated explanation with a checked mathematical result.

## System architecture

`SIRM` describes the full reasoning architecture. `SIRM-Core` is its control plane and execution runtime.

```mermaid
flowchart TD
    U[User problem] --> M[Model provider: future adapter]
    M -. proposes structured task .-> C[Contract and policy validation]
    U --> C
    C --> R[SIRM-Core runtime]
    R --> A[ARITHION typed adapter]
    A --> T[Type checking]
    T --> X[Exact execution]
    X --> E[Result and execution trace]
    P[Proof object v2] --> K[ARITHION primary checker]
    P --> I[Independent Fraction verifier]
    K --> V[Evidence cross-check]
    I --> V
    V --> E
    E --> O[Evidence-labelled response]
    R --> L[Append-only SQLite audit ledger]
    L --> H[SHA-256 hash chain]
```

The model-provider connection is planned, not implemented in the current build. The current service accepts structured tasks directly and demonstrates the deterministic execution, evidence, and persistent audit layers independently of a provider.

### Separation of responsibilities

| Component | Responsibility | Authority boundary |
|---|---|---|
| Model provider | Interpret language and propose plans, formulas, or tool requests | Untrusted proposer; cannot execute tools or assign evidence labels |
| SIRM-Core runtime | Validate requests, enforce resource bounds, route operations, record traces | Controls which operations may run and which status may be returned |
| ARITHION | Execute supported typed exact computations | Exact for its implemented finite semantics; does not prove arbitrary model claims |
| Primary proof kernel | Check supported proof-object v2 derivations | Checks only the proof calculus and supplied assumptions |
| Independent verifier | Independently check the same proof-object bytes | Agreement is required; assumptions are not proved |
| Audit ledger | Persist outcomes, digests, engine metadata, and traces in a hash-linked sequence | Tamper-evident local record; not a signature or external timestamp |
| Response layer | Present results with evidence and limitations | Must not strengthen the evidence beyond what was established |

## What is implemented now

The initial SIRM-Core implementation is a working mathematical runtime, not a mock-up.

- **Scalar expressions:** exact addition, subtraction, multiplication, and negation over Q and Q(i).
- **Finite matrices:** exact addition, multiplication, and trace over both scalar domains.
- **Typed execution:** ARITHION type inference before evaluation.
- **Strict protocol:** canonical rational strings, duplicate-key rejection, no JSON floating-point values, explicit object fields, and bounded expression and matrix sizes.
- **Proof-object verification:** identical canonical bytes are checked by the primary ARITHION path and an independent Fraction-based verifier.
- **Evidence classification:** unconditional and conditional proof checks receive different labels; assumptions are never silently discharged.
- **Visible runtime:** HTTP API, browser dashboard, CLI demonstration, and ordered per-run traces.
- **Persistent audit ledger:** each POST request reaching the dispatcher is recorded, including successful, unsupported, malformed, and rejected outcomes. Startup verifies the existing SHA-256 chain before the server begins accepting requests; a damaged history blocks service startup. The append-only SQLite ledger has verification/export commands, explicit storage ceilings, and a verified snapshot/restore path.
- **Privacy default:** request bodies are not stored unless `--store-payloads` is explicitly enabled; request digests, responses, engine metadata, and traces are stored.
- **Fail-closed audit writes:** when a configured ledger cannot be written, the API returns `503 AUDIT_PERSISTENCE_FAILED` and does not release the computed result.
- **Capability registry:** `GET /v1/capabilities` serves a versioned inventory of implemented operations. Recognized but unavailable operations return `UNSUPPORTED` and are never executed.
- **Release-quality checks:** CI on Python 3.11–3.15, exact/adversarial tests, CodeQL static analysis, package build and metadata validation, isolated wheel installation, dependency vulnerability audit, and benchmark artifacts.

## Evidence is classified, not advertised

| Label | Meaning |
|---|---|
| `EXACT_COMPUTATION` | A supported finite operation was evaluated through the pinned ARITHION API using exact arithmetic. |
| `KERNEL_CHECKED` | Both proof-object v2 paths accepted the same canonical bytes and the assumption context is empty. |
| `CONDITIONALLY_KERNEL_CHECKED` | Both paths accepted the derivation, but it depends on a non-empty assumption context. |
| `REJECTED` | The request, type, resource limit, proof object, or verifier-agreement check failed. |

An exact computation is not automatically a theorem. A conditional derivation is not an unconditional proof. SHA-256 checks content integrity; it is not a digital signature or evidence that premises are true. The Python adapter and runtime are not claimed to be formally verified by Lean.

## Run locally

Python 3.11 or newer is required. CI currently exercises Python 3.11, 3.12, 3.13, 3.14, and 3.15.

```bash
python -m pip install --editable ".[test]"
python -m pytest -q
python -m sirm_core demo
```

Start the HTTP API, dashboard, and persistent audit ledger:

```bash
python -m sirm_core serve
```

Open `http://127.0.0.1:8765`. By default, the ledger is stored under `$XDG_STATE_HOME/sirm-core/audit.sqlite3` or `~/.local/state/sirm-core/audit.sqlite3`; `SIRM_AUDIT_DB` or `--audit-db` can select another path. Request payload capture is disabled by default. Storage is capped at 1 GiB by default (`SIRM_AUDIT_MAX_BYTES` changes the limit before startup); an oversized individual entry is rejected rather than silently omitted.

Verify or export the ledger:

```bash
python -m sirm_core audit verify --db ~/.local/state/sirm-core/audit.sqlite3
python -m sirm_core audit export --db ~/.local/state/sirm-core/audit.sqlite3 --output ./sirm-audit.jsonl
```

Create and verify a consistent SQLite backup:

```bash
python -m sirm_core audit backup --db ~/.local/state/sirm-core/audit.sqlite3 --output ./sirm-audit-backup.sqlite3
python -m sirm_core audit verify-backup --db ./sirm-audit-backup.sqlite3
```

The backup is an additional snapshot with a sidecar SHA-256 manifest; it does not truncate or rotate the active ledger. Verify the backup before restore. See the [backup and restore procedure](docs/audit-ledger.md#verified-backups-and-restore).

Run the deterministic adversarial benchmark corpus:

```bash
python -m sirm_core benchmark --corpus benchmarks/corpus-v1.json --repeats 2
```

The current versioned corpus contains 18 cases, including a deliberately false premise (1 = 2) that must remain conditional. The benchmark reports exact-result accuracy, proof-evidence classification, safe refusal accuracy, false acceptance (including evidence/result leakage on refused tasks), reproducibility, corpus provenance, request-digest matching, and in-process latency. CI runs it across the supported Python 3.11–3.15 matrix and archives each JSON report. Provider tokens and monetary cost remain unmeasured until provider adapters and pricing instrumentation are implemented. See the [benchmark methodology](benchmarks/README.md). The pre-release acceptance checklist is in [Release readiness](docs/RELEASE_READINESS.md), and release changes are recorded in the [changelog](CHANGELOG.md).

The HTTP service binds to loopback. A separate deployment gateway may provide external access, but authentication, authorization, tenant isolation, TLS termination, quotas, and gateway security must be enforced at that boundary. The audit database itself is never exposed through an HTTP endpoint. See the [audit ledger policy](docs/audit-ledger.md).

### HTTP endpoints

- `GET /v1/health` — service, engine, and audit-ledger status
- `GET /v1/capabilities` — versioned inventory of implemented operations and resource limits
- `POST /v1/compute`
- `POST /v1/verify/proof-object-v2`
- `GET /` — dashboard

See the [protocol specification](docs/protocol-v1.md) for schemas, limits, and response semantics.

## ARITHION dependency pin

The adapter is pinned to ARITHION v0.2.1 at commit:

`57f6454d4caecd32f795beae703561c881d8bdf8`

ARITHION remains a separate dependency under its own Apache-2.0 license. SIRM-Core does not relicense ARITHION or copy its implementation.

## Development roadmap

1. exact mathematical execution and strict task contracts;
2. proof-carrying evidence and independent verification;
3. visible runtime, persistent audit ledger, and capability negotiation;
4. OpenAI, Anthropic, and local-model adapters;
5. matched benchmarks and reproducible field testing;
6. security hardening and production deployment controls;
7. commercial licensing and release governance;
8. multi-user product interface and integrations.

See the [roadmap](docs/roadmap.md). Planned integrations and benchmarks are not represented as existing capabilities.

## Licensing and commercial use

SIRM-Core source and project documentation are distributed under **Business Source License 1.1 (BUSL-1.1)**.

The source is publicly inspectable. Copying, modification, redistribution, and non-production use are permitted under the license. The Additional Use Grant is `None`; production use therefore requires a separate commercial license or other written grant from the licensor. BUSL-1.1 is **source-available, not an Open Source license**. On the Change Date, or the fourth anniversary of the first public distribution of a specific version, whichever comes first, the version converts to GPL-2.0-or-later.

See [Licensing](docs/LICENSING.md) and [Third-party notices](THIRD_PARTY_NOTICES.md).

## Author and software citation

**Evgeny Zaprudnov**  
ORCID: [0009-0007-8052-390X](https://orcid.org/0009-0007-8052-390X)  
Research programme: [RFT-SIRM](https://github.com/RFT-SIRM)

Machine-readable citation and archive metadata are provided in `CITATION.cff` and `.zenodo.json`.

## Project documents

- [Architecture and trust boundaries](docs/architecture.md)
- [Task protocol v1](docs/protocol-v1.md)
- [Verification and evidence policy](docs/verification-policy.md)
- [Audit storage, integrity, and retention](docs/audit-ledger.md)
- [Development roadmap](docs/roadmap.md)
- [Commercial licensing](docs/LICENSING.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
- [Next-session handoff](docs/NEXT_SESSION.md)
- [Changelog](CHANGELOG.md)
- [Release readiness](docs/RELEASE_READINESS.md)
