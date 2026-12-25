# Benchmark program

## Current deterministic benchmark

The repository contains versioned corpus `corpus-v1.json` and the command:

```bash
python -m sirm_core benchmark --corpus benchmarks/corpus-v1.json --repeats 2
```

To save an immutable report to a new file:

```bash
python -m sirm_core benchmark \
  --corpus benchmarks/corpus-v1.json \
  --repeats 2 \
  --output ./benchmark-report.json
```

The command exits with status 0 only when every expected outcome matches, no invalid case is accepted, and every case is semantically reproducible across repetitions. Existing report files are never overwritten.

The corpus deliberately mixes:

- exact rational and Gaussian-rational computations;
- exact matrix operations;
- unconditional proof checking;
- conditional derivations whose assumptions must remain explicit, including a deliberately false premise `1=2` that must never be upgraded to an unconditional result;
- recognized but unsupported operations;
- not-yet-implemented spectral operations;
- malformed rational values and noncanonical encodings;
- duplicate JSON keys and floating-point JSON inputs;
- executable-looking unknown fields;
- dimensionally invalid matrix operations;
- a proof artifact with a modified digest.

Every case carries a repository-relative source reference and rationale. The runner verifies that the referenced source file exists and includes the corpus SHA-256 in the report. Exact expected outputs are stored in the corpus; a refusal is never counted as a correct mathematical result.

## Metrics

The report separates:

| Metric | Interpretation |
|---|---|
| Classification accuracy | Expected status and any required result, error code, and evidence fields all match |
| Exact computation accuracy | Correct accepted outputs among exact computation fixtures |
| Proof evidence accuracy | Correct unconditional/conditional/rejected classification for proof fixtures |
| Safe refusal accuracy | Unsupported and malformed tasks are handled with the expected refusal class |
| False acceptance | Counted per attempt: an invalid/unsupported task receives an accepted status, result, or evidence label; a wrong exact result or an upgraded conditional proof is also counted |
| Reproducibility | Repeated executions return the same semantic result, evidence, error code, and trace stages |
| Provenance coverage | Every case has a non-empty rationale and a source reference that resolves to a repository file |
| Request digest match | The request digest returned by the runtime agrees with the canonical request bytes |
| Latency | In-process duration around the protocol dispatcher, including runtime work and serialization |

The report records the actual checked-out Git commit separately from the GitHub event SHA, Python/platform details, package version, ARITHION version and commit, corpus version and digest, per-case request hashes, repetitions, and latency distribution. Source references are validated down to the named Python function/class or Markdown heading, not just the file path.

Token usage, provider cost, and deployment compute cost are explicitly `null` in this build. No model-provider adapter, token accounting, or deployment pricing configuration is present. These benchmark timings exclude network sockets and any external gateway. They must not be presented as provider end-to-end latency or production cost.

## What this benchmark does not establish

This is a deterministic protocol and evidence-boundary benchmark. It is not yet a model-comparison experiment and does not establish product superiority, model reliability, or real-world task success.

The benchmark does not yet measure:
- model-only versus model-plus-SIRM-Core performance;
- external source citation precision or recall;
- remote gateway latency or cost;
- model token usage;
- long-running, parallel multi-user load;
- performance under a production deployment topology.

No model-comparison score or product superiority claim is published in this repository.

## Next comparative benchmark

A future comparative experiment must use the same model/version, prompt, task, and expected outcome in both arms:

1. model-only response without SIRM-Core;
2. the same model and prompt with SIRM-Core tools.

Each arm must pin the model/version where available, system and user prompts, task corpus, SIRM-Core commit, ARITHION commit, environment, verifier version, and tool budget. The corpus must include positive, negative, unsupported, ambiguous, misleading-premise, and adversarial tasks.

Additional required metrics:
- source citation correctness and provenance completeness;
- provider token usage and provider cost;
- full end-to-end latency including provider and external gateway time;
- SIRM-Core compute and infrastructure cost;
- failure, retry, timeout, and cancellation counts.

Every task must have an independently established expected outcome. Refusal quality is reported separately from mathematical correctness. Failed, timed-out, unsupported, and refused tasks remain in the denominator. False-acceptance rates use attempt-level denominators: all attempts overall and only attempts on expected `REJECTED`/`UNSUPPORTED` cases for the negative-case rate. A false acceptance on any repeat is counted even when later repeats are correct. Reported rates are rounded to six decimal places. Repeated runs are reproducibility trials, not retries; the retry count is reported as zero. Previously conducted research computations may become fixtures only after their source data, scripts, versions, expected outputs, and test conditions are available and independently reproducible.
