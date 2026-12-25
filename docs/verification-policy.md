# Verification policy and evidence labels

## Governing rule

A language model, API client, or user-supplied string cannot assign an evidence label. Only the SIRM-Core runtime may issue a label after the designated operation or verifier has completed.

The label describes exactly what was checked. It must not be broadened in user interfaces, logs, reports, benchmarks, or marketing copy.

## Evidence labels

| Label | Issued when | Does not mean |
|---|---|---|
| `EXACT_COMPUTATION` | A supported finite operation ran through the pinned ARITHION typed API using exact Q or Q(i) arithmetic. | A universal theorem, proof object, or correctness of an arbitrary model explanation. |
| `KERNEL_CHECKED` | ARITHION primary proof-object v2 decoder/kernel and independent Fraction-based verifier accept the same canonical bytes, with an empty assumption context. | Formal verification of the Python programs or truth of an externally supplied premise. |
| `CONDITIONALLY_KERNEL_CHECKED` | Both verification paths accept the proof object and its assumption context is non-empty. | Proof of the assumptions, consistency, satisfiability, or unconditional truth. |
| `REJECTED` | A contract, type, resource, proof, or cross-verifier check fails. | That the underlying mathematical proposition is false in every interpretation. |

## Capability outcome

`UNSUPPORTED` is an operation-resolution status, not an evidence label. The runtime returns it when a syntactically valid request names an operation that this build recognizes but does not implement. The response carries `CAPABILITY_UNAVAILABLE` and the capability identifier; no computation is performed, no result is accepted, and no evidence label is assigned.

The current recognized-but-unavailable operations are scalar `div` and `pow_int`, and matrix `det` and `commutator`. They are intentionally excluded from the implemented capability inventory. Unknown operation names, malformed contracts, invalid types, and resource-limit violations remain `REJECTED`.

The capability registry is the source of truth for operations implemented by the running build. A client must not infer support from an operation being recognized by the request parser.

## Proof-object v2 assumptions

ARITHION's v0.2 calculus proves a conclusion from the ordered assumptions supplied in the object. It does not prove those assumptions, establish their consistency, or discharge them. SIRM-Core preserves the assumption count and conditional label. Consumers must retain the proof object's full assumption context.

## Digest semantics

The SHA-256 field binds the canonical proof-object content against accidental or malicious content changes. It is not a digital signature, identity assertion, certificate of origin, or proof that premises are true.

## Trusted computing base

For the current release, the operational trust boundary includes:

- Python interpreter and runtime;
- ARITHION v0.2.1 Python implementations;
- SIRM-Core adapter, contract parser, runtime, and HTTP service;
- ARITHION primary proof-object decoder/kernel and independent verifier.

The Lean results bundled with ARITHION concern explicitly defined formal models and stated assumptions. They do not establish universal source-level refinement of the Python SIRM-Core runtime or all ARITHION Python components. SIRM-Core does not claim that its adapter is Lean-verified.

## Required reporting

Every published result or benchmark must record:

- task corpus identifier and task hash;
- SIRM-Core commit and package version;
- exact ARITHION commit;
- operation and scalar domain;
- evidence label;
- assumption context where applicable;
- pass, rejection, or unsupported outcome;
- environment and execution time for performance measurements.

Never collapse exact computation, finite testing, conditional kernel checking, numerical approximation, and formal theorem proving into one generic word such as "verified".
