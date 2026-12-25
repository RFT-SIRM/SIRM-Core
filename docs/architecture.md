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
```

## 5. Current implementation boundary

- `POST /v1/compute`: scalar expressions over Q/Q(i) and finite matrix add/multiply/trace over Q/Q(i);
- `POST /v1/verify/proof-object-v2`: dual verification of canonical ARITHION proof-object v2;
- `GET /v1/health`: engine metadata and compact capability identifiers;
- `GET /v1/capabilities`: versioned capability inventory and active resource limits, served from the same registry used to derive health capability identifiers;
- `GET /`: local dashboard showing the server-produced trace;
- CLI: deterministic demonstration, local server, and proof-object file verification.

The capability inventory contains the implemented scalar operations add/subtract/multiply/negate over Q and Q(i), matrix add/multiply/trace over Q and Q(i), and proof-object v2 dual verification. Recognized but unavailable scalar operations (`div`, `pow_int`) and matrix operations (`det`, `commutator`) are not advertised as implemented; valid requests for them return `UNSUPPORTED` and are not executed.

The server runs on loopback by default. Remote binding, authentication, tenant isolation, persistence, billing, and hosted service operation are not implemented.

## 6. Evidence and formalization boundaries

A proof kernel checks a derivation relative to its specified calculus and assumptions. It does not prove externally supplied assumptions, establish their consistency, or turn an arbitrary model explanation into a theorem.

The Lean models shipped with ARITHION concern explicitly defined formal models and assumptions. They do not establish universal source-level refinement of the Python ARITHION implementation or the SIRM-Core adapter/runtime. SIRM-Core does not claim that its Python runtime is Lean-verified.

## 7. Security boundaries

The model provider is an untrusted requester. Every proposed task must pass a strict schema and resource budget. No arbitrary Python execution, shell execution, filesystem access, or provider-proposed executable code is part of the task protocol.

The local HTTP service is loopback-only until production security is implemented. The current service has no authentication, authorization, tenant isolation, quotas, or secure remote deployment configuration.

## 8. Planned components

- OpenAI Responses API and Anthropic Messages API adapters;
- controlled tool loop with allowlisted operations and strict argument schemas;
- model-independent task/run records and replay;
- cancellation, retries, timeouts, token and cost accounting;
- reproducible model-only versus model-plus-SIRM-Core benchmarks;
- remote deployment, authentication, tenant isolation, and production security;
- multi-user interface, enterprise packaging, and MCP server.
