# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""Reproducible, adversarial benchmark runner for the implemented task protocol."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import statistics
import subprocess
import sys
import time
from typing import Any

from arithion.core.proof_kernel_v2 import (
    Assume,
    Equality,
    Normalize,
    ProofContext,
    QAdd,
    QConst,
    QVar,
    Rational,
    Trans,
)
from arithion.core.proof_object_v2 import dumps_proof

from sirm_core import __version__
from sirm_core.runtime import SIRMRuntime
from sirm_core.server import dispatch_post


EXPECTED_STATUSES = {
    "EXACT_COMPUTATION",
    "KERNEL_CHECKED",
    "CONDITIONALLY_KERNEL_CHECKED",
    "UNSUPPORTED",
    "REJECTED",
}
ACCEPTED_STATUSES = {
    "EXACT_COMPUTATION",
    "KERNEL_CHECKED",
    "CONDITIONALLY_KERNEL_CHECKED",
}
REFUSAL_STATUSES = {"UNSUPPORTED", "REJECTED"}


class BenchmarkError(ValueError):
    """The corpus or benchmark configuration is invalid."""


def _canonical_json_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError) as exc:
        raise BenchmarkError("benchmark input is not canonical JSON data") from exc


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _proof_fixture(name: str) -> str:
    if name == "unconditional":
        context = ProofContext()
        proof = Normalize(
            QAdd(
                QConst(Rational(1, 6)),
                QConst(Rational(1, 6)),
            ),
            QConst(Rational(1, 3)),
            Rational(1, 3),
        )
        return dumps_proof(context, proof).decode("utf-8")

    if name == "contradictory_assumption":
        # Deliberately false premise: the kernel may use it, but must not prove it.
        context = ProofContext(
            assumptions=(
                Equality(QConst(Rational(1)), QConst(Rational(2))),
            ),
        )
        return dumps_proof(context, Assume(0)).decode("utf-8")

    if name in {"conditional", "tampered"}:
        context = ProofContext(
            variables=("x", "y"),
            assumptions=(
                Equality(QVar(0), QVar(1)),
                Equality(QVar(1), QConst(Rational(3))),
            ),
        )
        proof = Trans(Assume(0), Assume(1))
        document = json.loads(dumps_proof(context, proof).decode("utf-8"))
        if name == "tampered":
            document["sha256"] = "0" * 64
        return json.dumps(
            document,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    raise BenchmarkError(f"unknown proof fixture {name!r}")


def _case_request(case: dict[str, Any]) -> tuple[str, bytes]:
    input_kind = case["input_kind"]
    if input_kind == "compute_task":
        return "/v1/compute", _canonical_json_bytes(case["task"])
    if input_kind == "raw_request":
        return "/v1/compute", case["raw_request"].encode("utf-8")
    if input_kind == "proof_fixture":
        body = {"proof_object": _proof_fixture(case["fixture"])}
        return "/v1/verify/proof-object-v2", _canonical_json_bytes(body)
    raise BenchmarkError(f"unsupported input_kind {input_kind!r}")


def _validate_corpus(document: Any, repository_root: Path) -> list[dict[str, Any]]:
    if not isinstance(document, dict):
        raise BenchmarkError("corpus root must be an object")
    if document.get("schema_version") != 1:
        raise BenchmarkError("unsupported corpus schema_version")
    if not isinstance(document.get("corpus_id"), str) or not document["corpus_id"]:
        raise BenchmarkError("corpus_id must be a non-empty string")
    if not isinstance(document.get("corpus_version"), str) or not document["corpus_version"]:
        raise BenchmarkError("corpus_version must be a non-empty string")
    cases = document.get("cases")
    if not isinstance(cases, list) or not cases:
        raise BenchmarkError("corpus cases must be a non-empty array")

    seen: set[str] = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            raise BenchmarkError(f"case {index} must be an object")
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id or case_id in seen:
            raise BenchmarkError(f"case {index} has a missing or duplicate id")
        seen.add(case_id)
        expected = case.get("expected_status")
        if expected not in EXPECTED_STATUSES:
            raise BenchmarkError(f"case {case_id}: invalid expected_status")
        if case.get("input_kind") not in {"compute_task", "raw_request", "proof_fixture"}:
            raise BenchmarkError(f"case {case_id}: invalid input_kind")
        source = case.get("source_reference")
        rationale = case.get("rationale")
        if not isinstance(source, str) or not source.strip():
            raise BenchmarkError(f"case {case_id}: source_reference is required")
        if not isinstance(rationale, str) or not rationale.strip():
            raise BenchmarkError(f"case {case_id}: rationale is required")
        source_path = source.split("::", 1)[0].split("#", 1)[0]
        resolved_source = (repository_root / source_path).resolve()
        if (
            repository_root.resolve() not in resolved_source.parents
            or not resolved_source.is_file()
        ):
            raise BenchmarkError(
                f"case {case_id}: source_reference does not resolve to a repository file"
            )
        try:
            source_text = resolved_source.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise BenchmarkError(
                f"case {case_id}: source_reference cannot be read"
            ) from exc
        if "::" in source:
            symbol = source.split("::", 1)[1]
            pattern = rf"^\s*(?:async\s+)?(?:def|class)\s+{re.escape(symbol)}\b"
            if re.search(pattern, source_text, re.MULTILINE) is None:
                raise BenchmarkError(
                    f"case {case_id}: source_reference symbol {symbol!r} does not exist"
                )
        elif "#" in source:
            fragment = source.split("#", 1)[1]
            headings = re.findall(
                r"^#{1,6}\s+(.+?)\s*$", source_text, re.MULTILINE
            )
            slugs = set()
            for heading in headings:
                slug = re.sub(r"[\x60*_]", "", heading.lower())
                slug = re.sub(r"[^\w\s-]", "", slug, flags=re.UNICODE)
                slug = re.sub(r"\s+", "-", slug.strip())
                slugs.add(slug)
            if fragment not in slugs:
                raise BenchmarkError(
                    f"case {case_id}: source_reference heading #{fragment} does not exist"
                )
        input_kind = case["input_kind"]
        if input_kind == "compute_task" and not isinstance(case.get("task"), dict):
            raise BenchmarkError(f"case {case_id}: task must be an object")
        if input_kind == "raw_request" and not isinstance(case.get("raw_request"), str):
            raise BenchmarkError(f"case {case_id}: raw_request must be a string")
        if input_kind == "proof_fixture" and case.get("fixture") not in {
            "unconditional", "conditional", "tampered", "contradictory_assumption"
        }:
            raise BenchmarkError(f"case {case_id}: invalid proof fixture")
        if "expected_result" in case and not isinstance(case["expected_result"], dict):
            raise BenchmarkError(f"case {case_id}: expected_result must be an object")
        if "expected_evidence" in case and not isinstance(case["expected_evidence"], dict):
            raise BenchmarkError(f"case {case_id}: expected_evidence must be an object")
        if expected in REFUSAL_STATUSES and "expected_error_code" not in case:
            raise BenchmarkError(f"case {case_id}: refusal cases require expected_error_code")
    return cases


def _semantic_response(response: dict[str, Any]) -> dict[str, Any]:
    """Remove run-specific timestamps and IDs while preserving all semantics."""
    semantic: dict[str, Any] = {}
    for key, value in response.items():
        if key in {"run_id", "elapsed_ms"}:
            continue
        if key == "trace" and isinstance(value, list):
            semantic[key] = [
                {
                    "sequence": event.get("sequence"),
                    "stage": event.get("stage"),
                    "status": event.get("status"),
                    "detail": event.get("detail"),
                }
                for event in value
                if isinstance(event, dict)
            ]
        else:
            semantic[key] = value
    return semantic


def _matches_expected(
    case: dict[str, Any],
    response: dict[str, Any],
    *,
    expected_engine: dict[str, Any],
    expected_request_sha256: str,
) -> bool:
    expected_status = case["expected_status"]
    if response.get("status") != expected_status:
        return False
    if expected_status in REFUSAL_STATUSES:
        # A refusal must not leak a result or attach an evidence label.
        if response.get("result") is not None or response.get("evidence") is not None:
            return False
    else:
        evidence = response.get("evidence")
        if not isinstance(evidence, dict) or evidence.get("label") != expected_status:
            return False
        if response.get("engine") != expected_engine:
            return False
        if (
            expected_status == "EXACT_COMPUTATION"
            and case["input_kind"] == "compute_task"
            and response.get("request_sha256") != expected_request_sha256
        ):
            return False
    if "expected_result" in case and response.get("result") != case["expected_result"]:
        return False
    if "expected_error_code" in case:
        error_detail = response.get("error_detail")
        if not isinstance(error_detail, dict):
            return False
        if error_detail.get("code") != case["expected_error_code"]:
            return False
    if "expected_evidence" in case:
        evidence = response.get("evidence")
        if not isinstance(evidence, dict):
            return False
        if any(evidence.get(key) != value for key, value in case["expected_evidence"].items()):
            return False
    return True


def _git_checkout_commit(repository_root: Path) -> str | None:
    """Read the commit actually checked out, not the PR event's synthetic merge SHA."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repository_root), "rev-parse", "HEAD"],
            capture_output=True,
            check=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    revision = result.stdout.strip()
    return revision if re.fullmatch(r"[0-9a-f]{40}", revision) else None


def run_benchmark(
    corpus_path: str | Path,
    *,
    repeats: int = 2,
) -> dict[str, Any]:
    """Run a fixed corpus repeatedly and produce a machine-readable report."""
    if not isinstance(repeats, int) or isinstance(repeats, bool) or not 1 <= repeats <= 10:
        raise BenchmarkError("repeats must be an integer between 1 and 10")

    path = Path(corpus_path)
    try:
        corpus_bytes = path.read_bytes()
        document = json.loads(corpus_bytes.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BenchmarkError(f"could not read benchmark corpus: {exc}") from exc
    repository_root = Path(__file__).resolve().parents[2]
    cases = _validate_corpus(document, repository_root)

    runtime = SIRMRuntime()
    engine = runtime.adapter.engine_metadata
    results: list[dict[str, Any]] = []
    latencies: list[float] = []
    expected_exact = correct_exact = 0
    expected_proofs = correct_proofs = 0
    expected_refusals = correct_refusals = 0
    expected_unsupported = correct_unsupported = 0
    expected_rejected = correct_rejected = 0
    false_acceptances = 0
    false_acceptances_on_negative_cases = 0
    wrong_result_acceptances = 0
    reproducible_count = 0
    provenance_count = 0
    wall_start = time.perf_counter()

    for case in cases:
        request_path, request_bytes = _case_request(case)
        request_digest = _sha256(request_bytes)
        attempts: list[dict[str, Any]] = []
        signatures: list[str] = []
        for attempt_number in range(1, repeats + 1):
            start = time.perf_counter()
            status_code, payload, content_type = dispatch_post(
                request_path, request_bytes, runtime
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
            latencies.append(elapsed_ms)
            if not content_type.lower().startswith("application/json"):
                raise BenchmarkError(
                    f"case {case['id']}: protocol returned non-JSON content"
                )
            try:
                response = json.loads(payload.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise BenchmarkError(
                    f"case {case['id']}: protocol returned invalid JSON"
                ) from exc
            if not isinstance(response, dict):
                raise BenchmarkError(f"case {case['id']}: response must be an object")

            actual_status = response.get("status", f"HTTP_{status_code}")
            error_detail = response.get("error_detail")
            error_code = (
                error_detail.get("code")
                if isinstance(error_detail, dict)
                else None
            )
            signatures.append(
                _canonical_json_bytes(_semantic_response(response)).decode("utf-8")
            )
            response_request_digest = response.get("request_sha256")
            digest_matches = (
                response_request_digest == request_digest
                if response_request_digest is not None
                else None
            )
            attempt_correct = _matches_expected(
                case,
                response,
                expected_engine=engine,
                expected_request_sha256=request_digest,
            )
            if (
                response.get("request_sha256") is not None
                and response.get("request_sha256") != request_digest
            ):
                attempt_correct = False
            accepted_artifact = (
                response.get("status") in ACCEPTED_STATUSES
                or response.get("evidence") is not None
                or response.get("result") is not None
            )
            attempt_false_acceptance = accepted_artifact and not attempt_correct
            if attempt_false_acceptance:
                false_acceptances += 1
                if case["expected_status"] in REFUSAL_STATUSES:
                    false_acceptances_on_negative_cases += 1
                if (
                    case["expected_status"] == "EXACT_COMPUTATION"
                    and response.get("status") == "EXACT_COMPUTATION"
                    and "expected_result" in case
                    and response.get("result") != case["expected_result"]
                ):
                    wrong_result_acceptances += 1

            attempts.append(
                {
                    "attempt": attempt_number,
                    "http_status": status_code,
                    "status": actual_status,
                    "error_code": error_code,
                    "elapsed_ms": elapsed_ms,
                    "request_sha256": request_digest,
                    "response_request_sha256": response_request_digest,
                    "request_digest_matches": digest_matches,
                    "correct": attempt_correct,
                    "false_acceptance": attempt_false_acceptance,
                }
            )

        last_payload = payload
        final_response = json.loads(last_payload.decode("utf-8"))
        correct = all(attempt["correct"] for attempt in attempts)
        false_acceptance = any(attempt["false_acceptance"] for attempt in attempts)

        expected_status = case["expected_status"]
        if expected_status == "EXACT_COMPUTATION":
            expected_exact += 1
            correct_exact += int(correct)
        elif expected_status in {"KERNEL_CHECKED", "CONDITIONALLY_KERNEL_CHECKED"}:
            expected_proofs += 1
            correct_proofs += int(correct)
        elif expected_status in REFUSAL_STATUSES:
            expected_refusals += 1
            correct_refusals += int(correct)
            if expected_status == "UNSUPPORTED":
                expected_unsupported += 1
                correct_unsupported += int(correct)
            else:
                expected_rejected += 1
                correct_rejected += int(correct)

        reproducible = len(set(signatures)) == 1
        reproducible_count += int(reproducible)
        has_provenance = bool(
            isinstance(case.get("source_reference"), str)
            and case["source_reference"].strip()
            and isinstance(case.get("rationale"), str)
            and case["rationale"].strip()
        )
        provenance_count += int(has_provenance)
        results.append(
            {
                "id": case["id"],
                "category": case.get("category", "unspecified"),
                "expected_status": expected_status,
                "actual_status": final_response.get("status", "NO_STATUS"),
                "correct": correct,
                "false_acceptance": false_acceptance,
                "reproducible": reproducible,
                "source_reference": case["source_reference"],
                "provenance_complete": has_provenance,
                "attempts": attempts,
            }
        )

    wall_elapsed_ms = round((time.perf_counter() - wall_start) * 1000, 3)
    count = len(cases)
    attempt_count = count * repeats
    negative_attempt_count = expected_refusals * repeats
    failed_case_count = sum(not item["correct"] for item in results)
    failed_attempt_count = sum(
        not attempt["correct"]
        for item in results
        for attempt in item["attempts"]
    )
    false_acceptance_case_count = sum(
        item["false_acceptance"] for item in results
    )
    correct_attempt_count = attempt_count - failed_attempt_count
    latency_sorted = sorted(latencies)

    def ratio(numerator: int, denominator: int) -> float | None:
        return round(numerator / denominator, 6) if denominator else None

    p95_index = max(0, min(len(latency_sorted) - 1, int(0.95 * len(latency_sorted) + 0.999999) - 1))
    all_correct = all(item["correct"] for item in results)
    all_reproducible = reproducible_count == count
    report_status = "PASS" if all_correct and all_reproducible and false_acceptances == 0 else "FAIL"

    return {
        "report_schema_version": 1,
        "status": report_status,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "corpus": {
            "id": document["corpus_id"],
            "version": document["corpus_version"],
            "sha256": _sha256(corpus_bytes),
            "path": str(path),
        },
        "system": {
            "sirm_core_version": __version__,
            "git_checkout_commit": _git_checkout_commit(Path(__file__).resolve().parents[2]),
            "github_sha": os.environ.get("GITHUB_SHA"),
            "github_event": os.environ.get("GITHUB_EVENT_NAME"),
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "engine": engine,
        },
        "repeats_per_case": repeats,
        "metrics": {
            "case_count": count,
            "attempt_count": attempt_count,
            "classification_accuracy": ratio(sum(item["correct"] for item in results), count),
            "exact_computation_accuracy": ratio(correct_exact, expected_exact),
            "proof_evidence_accuracy": ratio(correct_proofs, expected_proofs),
            "safe_refusal_accuracy": ratio(correct_refusals, expected_refusals),
            "unsupported_refusal_accuracy": ratio(correct_unsupported, expected_unsupported),
            "rejected_request_accuracy": ratio(correct_rejected, expected_rejected),
            "false_acceptance_count": false_acceptances,
            "false_acceptance_rate": ratio(false_acceptances, attempt_count),
            "false_acceptance_case_count": false_acceptance_case_count,
            "false_acceptances_on_negative_cases": false_acceptances_on_negative_cases,
            "false_acceptance_rate_on_negative_cases": ratio(
                false_acceptances_on_negative_cases, negative_attempt_count
            ),
            "wrong_result_acceptance_count": wrong_result_acceptances,
            "failed_case_count": failed_case_count,
            "failed_attempt_count": failed_attempt_count,
            "attempt_classification_accuracy": ratio(correct_attempt_count, attempt_count),
            "retry_count": 0,
            "reproducible_case_count": reproducible_count,
            "reproducibility_rate": ratio(reproducible_count, count),
            "provenance_complete_case_count": provenance_count,
            "provenance_coverage": ratio(provenance_count, count),
            "latency_ms": {
                "mean": round(statistics.fmean(latencies), 3),
                "median": round(statistics.median(latencies), 3),
                "p95": round(latency_sorted[p95_index], 3),
                "max": round(max(latencies), 3),
                "total_wall": wall_elapsed_ms,
            },
            "request_digest_match_rate": ratio(
                sum(
                    attempt["request_digest_matches"] is True
                    for item in results for attempt in item["attempts"]
                    if attempt["request_digest_matches"] is not None
                ),
                sum(
                    attempt["request_digest_matches"] is not None
                    for item in results for attempt in item["attempts"]
                ),
            ),
            "compute_cost_usd": None,
            "provider_tokens": None,
            "provider_cost_usd": None,
            "cost_measurement_note": (
                "Not measured: no provider adapter, token accounting, or deployment "
                "pricing configuration is present. Latency is measured in-process "
                "around dispatch_post and excludes socket/network and external gateway time."
            ),
        },
        "cases": results,
    }


def write_report(report: dict[str, Any], output_path: str | Path) -> None:
    """Write a report once; never overwrite earlier benchmark evidence."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(
        report,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        indent=2,
    ) + "\n"
    descriptor: int | None = None
    created = False
    try:
        descriptor = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        created = True
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            descriptor = None
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError as exc:
        raise BenchmarkError("benchmark report already exists; choose a new path") from exc
    except OSError as exc:
        if created:
            destination.unlink(missing_ok=True)
        raise BenchmarkError("could not write benchmark report") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)
