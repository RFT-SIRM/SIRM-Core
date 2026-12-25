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
