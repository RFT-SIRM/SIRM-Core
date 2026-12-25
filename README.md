# SIRM-Core

**Evidence-gated reasoning runtime with an exact mathematical execution layer.**

SIRM-Core is a provider-independent runtime that accepts structured mathematical tasks, submits supported operations to a pinned ARITHION engine, and returns exact results together with an auditable execution trace. It also validates ARITHION proof-object v2 through the primary checker and an independent Fraction-based verifier.

The project is being built as a commercial-grade system. Its first milestone is deliberately narrow: a correct, reproducible mathematical execution and evidence boundary before live model-provider integrations.

## Current implementation

- Exact scalar expressions over \(\mathbb{Q}\) using ARITHION typed terms and its type checker/evaluator.
- Exact finite matrix addition, multiplication, and trace over \(\mathbb{Q}\) and \(\mathbb{Q}(i)\).
- Strict, bounded JSON contracts: canonical rational components, explicit fields, expression depth/node limits, matrix dimension limits, and request-size limits.
- Proof-object v2 verification through both ARITHION's primary decoder/kernel and its separately implemented Fraction-based verifier.
- Explicit evidence labels. A computed value is not called a proof; conditional proofs retain their assumptions.
- Local HTTP API, browser dashboard, CLI demonstration, and per-run trace.
- CI on Python 3.11 and 3.13.

## What this release does not claim

SIRM-Core v0.1 does not provide a general theorem prover, unrestricted natural-language reasoning, a verified Python runtime, or a universal correctness guarantee for model-generated answers. The current mathematical operations are a defined finite fragment. Proof-object v2 verifies rational equality derivations only; a non-empty assumption context remains conditional. A SHA-256 digest is an integrity check, not a signature or proof of truth.

Live OpenAI/Anthropic API adapters, remote multi-user service, authentication, billing, and commercial licensing terms are not part of the initial computational milestone. They are tracked in the roadmap rather than represented as implemented features.

## Architecture

1. **Task contract** — validates the operation, input fields, exact scalar encodings, and resource bounds.
2. **ARITHION adapter** — builds typed ARITHION terms or exact matrix objects, performs type inference, and evaluates supported operations.
3. **Evidence verifier** — decodes proof-object v2 with the primary checker, then independently verifies the same bytes.
4. **Runtime** — records ordered execution events and attaches engine/version/proof metadata.
5. **Interfaces** — local HTTP API, browser dashboard, and CLI. Provider adapters will implement a separate interface in a later milestone.

See [Architecture](docs/architecture.md), [Protocol v1](docs/protocol-v1.md), [Verification policy](docs/verification-policy.md), and [Roadmap](docs/roadmap.md).

## Quick start

Python 3.11 or newer is required.

```bash
python -m pip install --editable ".[test]"
python -m pytest -q
python -m sirm_core demo
```

Start the local dashboard and API:

```bash
python -m sirm_core serve
```

Open http://127.0.0.1:8765. The server binds to loopback by default.

## API

- `GET /v1/health`
- `POST /v1/compute`
- `POST /v1/verify/proof-object-v2`

The request and response schemas, examples, limits, and evidence semantics are specified in [Protocol v1](docs/protocol-v1.md). The dashboard shows each run's validation, type-checking, execution, and verification stages.

## ARITHION dependency

The runtime depends on the public ARITHION Python package at the immutable v0.2.1 release commit:

`57f6454d4caecd32f795beae703561c881d8bdf8`

This pin is intentional. SIRM-Core does not copy or fork ARITHION's implementation. An engine upgrade requires a reviewed compatibility change and updated tests.

## Development discipline

- Read [NEXT_SESSION.md](docs/NEXT_SESSION.md) before continuing work in a new session.
- Keep claims aligned with the verification policy and measured evidence.
- Do not change the ARITHION pin without compatibility tests.
- Do not add a provider integration until the local mathematical and evidence contracts are stable.
- Keep benchmarks reproducible; never fabricate model-comparison or field-test results.
- No repository license is declared yet. The commercial licensing decision is tracked as an explicit roadmap item and must be settled before external redistribution or production deployment.

