# Architecture

## Design objective

SIRM-Core is the control plane between an external reasoning model and deterministic, explicitly bounded computational tools. The model is an untrusted proposer. SIRM-Core validates requests and decides which evidence label may be returned. ARITHION executes only the mathematical fragment that its current interfaces support.

## Trust-separated components

### 1. Provider boundary

The provider-neutral contract is in `src/sirm_core/providers/protocol.py`. A future adapter may submit prompts and return text or proposed tool calls. It must not execute proposed tools, assign evidence labels, or bypass the runtime. No live provider adapter is shipped in v0.1.

### 2. Protocol boundary

The protocol accepts strict JSON objects with explicit task kinds and operation tags. Rational inputs are canonical decimal numerator/denominator strings. JSON floating-point values are rejected at the HTTP boundary. Unknown fields and unsupported operations are rejected.

### 3. ARITHION adapter

The adapter is pinned to ARITHION v0.2.1 commit `57f6454d4caecd32f795beae703561c881d8bdf8`. It uses public APIs:

- `arithion.core.rational`, `Add`, `Mul`, `infer`, and `evaluate` for scalar terms;
- `arithion.core.gaussian` and `GAUSSIAN_RAT` for Q(i);
- `arithion.domains.matrix.Matrix` and typed `matrix` constants for finite matrices;
- `Trace`, `Add`, and `Mul` for matrix operations.

The adapter type-checks each operation before evaluation. It does not import ARITHION implementation files by relative path, duplicate the engine, or use Python float.

### 4. Evidence boundary

Proof-object v2 is processed twice over the exact same bytes:

1. `loads_proof` decodes the canonical envelope and invokes the primary Q-equality v0.2 checker.
2. `verify_proof_bytes` independently parses the format and verifies the derivation using `fractions.Fraction`.

The runtime compares kernel ID, digest, and conditional status. A disagreement is rejected. The result is `KERNEL_CHECKED` only if the accepted assumption context is empty; otherwise it is `CONDITIONALLY_KERNEL_CHECKED`.

### 5. Runtime and visible execution

The runtime records ordered stages for every accepted or rejected task. The local HTTP interface exposes the same JSON response to the browser dashboard and external clients. The dashboard renders the server-provided trace; it does not simulate computation in the browser.

## Runtime flow

```mermaid
flowchart TD
    U[User task] --> P[Strict protocol validation]
    P --> A[ARITHION adapter]
    A --> T[Type inference]
    T --> E[Exact evaluation]
    E --> R[Result normalization]
    R --> O[Evidence-labelled response]
    V[Proof-object v2] --> K[Primary ARITHION checker]
    V --> I[Independent Fraction verifier]
    K --> C[Cross-check metadata]
    I --> C
    C --> O
```

## Deliberate exclusions from v0.1

- No general theorem proving or arbitrary code execution.
- No arbitrary source-language compilation initiated from natural-language prompts.
- No model-provider network calls.
- No remote deployment, authentication, tenant isolation, or billing.
- No persistence of user tasks or provider conversations.
- No claim that Python adapter/runtime code is formally verified by Lean.

These exclusions are architectural boundaries, not hidden features.
