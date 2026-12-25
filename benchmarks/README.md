# Benchmark program

No model-comparison score or product superiority claim is published in this repository yet.

The benchmark program will compare:

1. a fixed model and prompt answering a task without SIRM-Core;
2. the same model, prompt, and task using SIRM-Core tools.

Each run must pin the model/version where available, prompts, task corpus, SIRM-Core commit, ARITHION commit, environment, and verifier version. The corpus must include positive, negative, unsupported, ambiguous, and adversarial tasks.

Required metrics:

- exact answer correctness;
- proof or certificate acceptance correctness;
- false acceptance rate;
- valid refusal and unsupported-task rate;
- end-to-end latency and per-stage latency;
- provider token usage and cost;
- SIRM-Core compute cost;
- failure and retry counts.

Every task must have an independently established expected outcome. Do not count a refusal as a correct mathematical result; report it separately as a safe handling outcome. Do not remove failed tasks from the denominator.

Previously conducted research computations may become benchmark fixtures only after their source data, scripts, versions, expected outputs, and test conditions are available and independently reproducible.
