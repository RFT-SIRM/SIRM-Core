# SIRM architecture and trust boundaries

## 1. Terminology and purpose

**SIRM** means **Synthetic Intelligence Reasoning Model**. It describes an architecture that synthesizes probabilistic model reasoning with deterministic symbolic computation, exact mathematical execution, proof checking, and traceable evidence.

SIRM-Core is not itself a trained foundation model. It is a provider-independent runtime and computational control core, intended to cooperate with external language models rather than claim that a language model has become infallible.

The word *synthetic* refers to the integration of complementary mechanisms:

- probabilistic interpretation and candidate-plan generation by a model provider;
- explicit, typed task contracts;
- deterministic execution through mathematical engines;
- proof/certificate checking by dedicated verifiers;
- evidence classification and an auditable execution record.

## 2. Why ARITHION is the mathematical foundation

ARITHION supplies explicit mathematical semantics that a probabilistic language model does not provide by itself. It contains exact scalar domains, typed mathematical expressions, finite-dimensional linear algebra, recursive tensor structures, versioned proof artifacts, independent verification procedures, and selected Lean formalizations.

SIRM-Core uses ARITHION as an engine rather than copying its implementation. Its adapter is pinned to ARITHION v0.2.1 at commit `57f6454d4caecd32f795beae703561c881d8bdf8`.

The current SIRM-Core bridge deliberately exposes only the subset that has been implemented and tested:

- typed scalar expressions over Q and Q(i);
- exact finite matrix addition, multiplication, and trace;
- ARITHION proof-object v2 primary and independent verification.

Other ARITHION capabilities are not implicitly available through the SIRM-Core API until a corresponding adapter, contract, test set, and documentation have been added.

## 3. Roles in the complete architecture

### Model provider — proposer

A future OpenAI, Anthropic, or local-model adapter may interpret natural-language input and propose a structured task or tool calls. Model output is untrusted input. A provider adapter must not execute its own proposed tools, write to the evidence log, or assign an evidence label.

### SIRM-Core runtime — controller

The runtime validates schemas and resource bounds, selects the mathematical adapter, invokes deterministic execution, passes proof artifacts to independent checkers, rejects malformed input and verifier disagreement, records ordered events and engine versions, and returns only the evidence label supported by completed checks.

### ARITHION — mathematical execution engine

ARITHION checks types before evaluating supported terms and performs operations over exact mathematical representations. The current API uses canonical rational numerator/denominator strings and rejects binary floating-point values as exact rational inputs.

### Proof verification — evidence gate

A proof-object v2 is processed over the same bytes by two paths:

1. ARITHION's primary canonical decoder and Q-equality v0.2 kernel;
2. its separately implemented Fraction-based independent verifier.

The runtime compares the kernel identifier, digest, and conditional status. Disagreement is rejected. A non-empty assumption context remains attached to the result and produces a conditional evidence label.

### Response layer — evidence-preserving explanation

A future model may help explain the result, but the explanation layer must preserve the exact output, trace, assumptions, engine version, and evidence class. It must not convert an exact computation into a theorem or remove a conditional premise.

## 4. Runtime flow

The provider edge is planned. The direct structured-task path and mathematical/evidence paths below are implemented. Machine-readable capability discovery is also implemented through `GET /v1/capabilities`.

```mermaid
flowchart TD
    U[User problem] -->|structured request now| C[Contract validation]
    U -. natural-language prompt in future .-> M[Model provider adapter]
    M -. proposed task only .-> C
    C --> R[SIRM-Core runtime]
    R --> A[ARITHION adapter]
    A --> T[Type inference]
    T --> X[Exact execution]
    X --> E[EXACT_COMPUTATION response and trace]
    P[Proof-object v2 bytes] --> K[Primary ARITHION checker]
    P --> I[Independent Fraction verifier]
    K --> V[Cross-check result metadata]
    I --> V
    V -->|agreement| Q[Evidence classification]
    V -->|disagreement| D[REJECTED]
    Q --> O[KERNEL_CHECKED or CONDITIONALLY_KERNEL_CHECKED]
    R --> L[Append-only audit ledger]
    L --> H[SHA-256 hash chain]
```

## 5. Current implementation boundary

- `POST /v1/compute`: scalar expressions over Q/Q(i) and finite matrix add/multiply/trace over Q/Q(i);
- `POST /v1/verify/proof-object-v2`: dual verification of canonical ARITHION proof-object v2;
- `GET /v1/health`: engine metadata, compact capability identifiers, and non-sensitive audit-ledger status when persistence is configured;
- `GET /v1/capabilities`: versioned capability inventory and active resource limits, served from the same registry used to derive health capability identifiers;
- `GET /`: browser dashboard;
- CLI: deterministic demonstration, HTTP service, and proof-object file verification;
- audit CLI: integrity verification, JSONL export, verified SQLite online backup, and backup verification before restore.

The capability inventory contains the implemented scalar operations add/subtract/multiply/negate over Q and Q(i), matrix add/multiply/trace over Q and Q(i), and proof-object v2 dual verification. Recognized but unavailable scalar operations (`div`, `pow_int`) and matrix operations (`det`, `commutator`) are not advertised as implemented; valid requests for them return `UNSUPPORTED` and are not executed.

### Audit persistence

The HTTP service creates a SQLite audit ledger by default. Its path is selected by `SIRM_AUDIT_DB`, then `XDG_STATE_HOME`, or the per-user state directory. The CLI may override it with `--audit-db`. The service persists successful, unsupported, and rejected POST outcomes before returning the response. Protocol parsing failures and oversized requests are also recorded when the request reaches the HTTP handler.

Each entry stores a request digest, response and response digest, operation, outcome, evidence label, engine metadata, ordered trace, timestamp, sequence number, and hashes linking it to the prior entry. Request bodies are omitted by default and may be captured only through the explicit `--store-payloads` option. A ledger write failure returns `503 AUDIT_PERSISTENCE_FAILED`; a computation result is not released without its configured audit record.

SQLite triggers reject ordinary updates and deletes. Normal service startup verifies the full existing chain before opening the listener; a damaged history prevents startup. The diagnostic CLI opens in verification mode so it can report exact integrity errors, and export remains blocked unless verification succeeds. The health endpoint reports the startup verification state, number of entries checked, allocated storage bytes, and configured ceiling without exposing the path. The default database ceiling is 1 GiB and the per-entry limit is 4 MiB; `SIRM_AUDIT_MAX_BYTES` configures a ceiling of at least 65,536 bytes.

The verifier checks SQLite integrity, sequence continuity, digests, and the full SHA-256 chain. This is tamper-evident storage, not cryptographic immutability: a privileged filesystem administrator can replace the database or recompute a chain. The digest is not a signature. SQLite does not encrypt the database at rest. Use encrypted persistent storage and separately controlled exports/backups when the deployment's data classification requires stronger operational protection.

Automatic record pruning is not enabled. Retention is operator-managed; export and verify the ledger before archival or secure disposal. The ledger is not exposed through an HTTP endpoint.

The server binds to loopback. A deployment may place an authenticated external gateway or reverse proxy in front of it, but such a gateway is outside this repository's implementation boundary. Authentication, authorization, TLS, tenant isolation, and request quotas must be enforced by that boundary before remote traffic is accepted.

## 6. Evidence and formalization boundaries

A proof kernel checks a derivation relative to its specified calculus and assumptions. It does not prove externally supplied assumptions, establish their consistency, or turn an arbitrary model explanation into a theorem.

The Lean models shipped with ARITHION concern explicitly defined formal models and assumptions. They do not establish universal source-level refinement of the Python ARITHION implementation or the SIRM-Core adapter/runtime. SIRM-Core does not claim that its Python runtime is Lean-verified.

An audit chain establishes integrity relationships among recorded entries. It does not establish the truth of a request, the correctness of an engine, the identity of an operator, or an external time of creation.

## 7. Security boundaries

The model provider is an untrusted requester. Every proposed task must pass a strict schema and resource budget. No arbitrary Python execution, shell execution, filesystem access, or provider-proposed executable code is part of the task protocol.

The package's own HTTP listener is loopback-only. Any external deployment gateway must independently provide authentication, authorization, TLS, tenant isolation, quotas, and request limits. Audit database files and backups must not be served as static assets or exposed through an HTTP file route.

The audit ledger is local SQLite storage with owner-only file permissions on POSIX systems. Request payload capture is opt-in. Automatic deletion is disabled so that the hash chain is not silently broken. Backups and exports should be stored separately from the service host and access-controlled. The hash chain is not a substitute for a signed remote checkpoint.

## 8. Planned components

- OpenAI Responses API and Anthropic Messages API adapters;
- controlled tool loop with allowlisted operations and strict argument schemas;
- model-independent task/run records and replay;
- cancellation, retries, timeouts, token and cost accounting;
- reproducible model-only versus model-plus-SIRM-Core benchmarks;
- security review and conformance testing of any external gateway;
- authentication, tenant isolation, and production controls for a native remote service;
- multi-user interface, enterprise packaging, and MCP server.
