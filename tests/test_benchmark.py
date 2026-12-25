# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

import json
from pathlib import Path

import pytest

from sirm_core.benchmark import BenchmarkError, run_benchmark, write_report


CORPUS = Path(__file__).resolve().parents[1] / "benchmarks" / "corpus-v1.json"


def test_adversarial_corpus_has_grounded_expected_outcomes():
    report = run_benchmark(CORPUS, repeats=2)

    assert report["status"] == "PASS"
    assert report["metrics"]["case_count"] >= 15
    assert report["metrics"]["classification_accuracy"] == 1.0
    assert report["metrics"]["exact_computation_accuracy"] == 1.0
    assert report["metrics"]["proof_evidence_accuracy"] == 1.0
    assert report["metrics"]["safe_refusal_accuracy"] == 1.0
    assert report["metrics"]["false_acceptance_count"] == 0
    assert report["metrics"]["reproducibility_rate"] == 1.0
    assert report["metrics"]["provenance_coverage"] == 1.0
    assert report["metrics"]["provider_tokens"] is None
    assert report["metrics"]["provider_cost_usd"] is None
    assert all(case["correct"] for case in report["cases"])


def test_benchmark_reports_conditional_evidence_without_upgrading_it():
    report = run_benchmark(CORPUS, repeats=1)
    case = next(
        item for item in report["cases"]
        if item["id"] == "proof-conditional-assumptions"
    )

    assert case["actual_status"] == "CONDITIONALLY_KERNEL_CHECKED"
    assert case["correct"] is True


def test_benchmark_rejects_invalid_repeat_count():
    with pytest.raises(BenchmarkError, match="repeats"):
        run_benchmark(CORPUS, repeats=0)


def test_benchmark_export_refuses_to_overwrite(tmp_path):
    report = run_benchmark(CORPUS, repeats=1)
    path = tmp_path / "reports" / "run.json"

    write_report(report, path)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["corpus"]["sha256"] == report["corpus"]["sha256"]

    with pytest.raises(BenchmarkError, match="already exists"):
        write_report(report, path)


def test_benchmark_counts_a_wrong_accepted_result_as_false_acceptance(monkeypatch):
    import sirm_core.benchmark as benchmark_module

    original_dispatch = benchmark_module.dispatch_post

    def corrupted_dispatch(path, raw_body, runtime):
        status, payload, content_type = original_dispatch(path, raw_body, runtime)
        task = json.loads(raw_body.decode("utf-8")) if path == "/v1/compute" else None
        if (
            isinstance(task, dict)
            and task.get("kind") == "scalar-expression"
            and task.get("expression", {}).get("op") == "add"
            and task.get("expression", {}).get("left", {}).get("numerator") == "1"
            and status == 200
        ):
            response = json.loads(payload.decode("utf-8"))
            response["result"]["value"] = {
                "numerator": "999",
                "denominator": "1",
            }
            payload = json.dumps(
                response, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        return status, payload, content_type

    monkeypatch.setattr(benchmark_module, "dispatch_post", corrupted_dispatch)
    report = run_benchmark(CORPUS, repeats=2)

    target = next(item for item in report["cases"] if item["id"] == "exact-q-add")
    assert report["status"] == "FAIL"
    assert target["correct"] is False
    assert target["false_acceptance"] is True
    assert report["metrics"]["false_acceptance_count"] >= 1
    assert report["metrics"]["wrong_result_acceptance_count"] == 2
    assert report["metrics"]["false_acceptance_rate"] == round(2 / report["metrics"]["attempt_count"], 6)


def test_benchmark_rejects_nonexistent_provenance_source(tmp_path):
    document = json.loads(CORPUS.read_text(encoding="utf-8"))
    document["cases"][0]["source_reference"] = "missing/not-a-real-source.py"
    invalid_corpus = tmp_path / "invalid-corpus.json"
    invalid_corpus.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(BenchmarkError, match="source_reference"):
        run_benchmark(invalid_corpus, repeats=1)



def test_benchmark_counts_evidence_leaked_on_a_refusal_as_false_acceptance(monkeypatch):
    import sirm_core.benchmark as benchmark_module

    original_dispatch = benchmark_module.dispatch_post

    def contradictory_dispatch(path, raw_body, runtime):
        status, payload, content_type = original_dispatch(path, raw_body, runtime)
        if path == "/v1/compute" and b'"operation":"det"' in raw_body:
            response = json.loads(payload.decode("utf-8"))
            assert response["status"] == "UNSUPPORTED"
            response["evidence"] = {"label": "EXACT_COMPUTATION"}
            payload = json.dumps(
                response, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        return status, payload, content_type

    monkeypatch.setattr(benchmark_module, "dispatch_post", contradictory_dispatch)
    report = run_benchmark(CORPUS, repeats=1)
    target = next(item for item in report["cases"] if item["id"] == "unsupported-determinant")

    assert report["status"] == "FAIL"
    assert target["correct"] is False
    assert target["false_acceptance"] is True
    assert report["metrics"]["false_acceptances_on_negative_cases"] == 1


def test_benchmark_rejects_a_source_reference_to_a_missing_symbol(tmp_path):
    document = json.loads(CORPUS.read_text(encoding="utf-8"))
    document["cases"][0]["source_reference"] = "tests/test_runtime.py::test_missing_symbol"
    invalid_corpus = tmp_path / "invalid-symbol-corpus.json"
    invalid_corpus.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(BenchmarkError, match="symbol"):
        run_benchmark(invalid_corpus, repeats=1)


def test_contradictory_proof_assumption_stays_conditional():
    report = run_benchmark(CORPUS, repeats=1)
    case = next(
        item for item in report["cases"]
        if item["id"] == "proof-contradictory-assumption"
    )

    assert case["expected_status"] == "CONDITIONALLY_KERNEL_CHECKED"
    assert case["actual_status"] == "CONDITIONALLY_KERNEL_CHECKED"
    assert case["correct"] is True



def test_benchmark_counts_a_transient_false_acceptance_on_any_repeat(monkeypatch):
    import sirm_core.benchmark as benchmark_module

    original_dispatch = benchmark_module.dispatch_post
    injected = False

    def intermittent_dispatch(path, raw_body, runtime):
        nonlocal injected
        status, payload, content_type = original_dispatch(path, raw_body, runtime)
        if path == "/v1/compute" and b'"operation":"det"' in raw_body and not injected:
            response = json.loads(payload.decode("utf-8"))
            assert response["status"] == "UNSUPPORTED"
            response["result"] = {"value": {"numerator": "1", "denominator": "1"}}
            payload = json.dumps(
                response, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
            injected = True
        return status, payload, content_type

    monkeypatch.setattr(benchmark_module, "dispatch_post", intermittent_dispatch)
    report = run_benchmark(CORPUS, repeats=2)
    target = next(item for item in report["cases"] if item["id"] == "unsupported-determinant")

    assert target["correct"] is False
    assert target["false_acceptance"] is True
    assert [attempt["false_acceptance"] for attempt in target["attempts"]] == [True, False]
    assert report["metrics"]["false_acceptance_count"] == 1
    assert report["metrics"]["false_acceptances_on_negative_cases"] == 1
    assert report["metrics"]["failed_attempt_count"] == 1
    assert report["metrics"]["false_acceptance_rate"] == round(1 / report["metrics"]["attempt_count"], 6)
    negative_attempt_count = (
        sum(case["expected_status"] in {"UNSUPPORTED", "REJECTED"} for case in report["cases"]) * 2
    )
    assert report["metrics"]["false_acceptance_rate_on_negative_cases"] == (
        round(1 / negative_attempt_count, 6)
    )
