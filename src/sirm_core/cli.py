# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""Command-line entry points for SIRM-Core."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from arithion.core.proof_kernel_v2 import (
    Normalize,
    ProofContext,
    QAdd,
    QConst,
    Rational,
)
from arithion.core.proof_object_v2 import dumps_proof

from sirm_core.audit import AuditStore
from sirm_core.benchmark import BenchmarkError, run_benchmark, write_report
from sirm_core.runtime import RuntimeRejected, SIRMRuntime
from sirm_core.server import serve


def _demo_proof_object() -> str:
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


def demo_payload() -> dict[str, Any]:
    runtime = SIRMRuntime()
    scalar_task = {
        "kind": "scalar-expression",
        "field": "Q",
        "expression": {
            "op": "add",
            "left": {"op": "q", "numerator": "1", "denominator": "3"},
            "right": {"op": "q", "numerator": "2", "denominator": "5"},
        },
    }
    matrix_task = {
        "kind": "matrix",
        "operation": "multiply",
        "field": "Q",
        "left": [
            [
                {"numerator": "1", "denominator": "1"},
                {"numerator": "2", "denominator": "1"},
            ],
            [
                {"numerator": "3", "denominator": "1"},
                {"numerator": "4", "denominator": "1"},
            ],
        ],
        "right": [
            [
                {"numerator": "2", "denominator": "1"},
                {"numerator": "0", "denominator": "1"},
            ],
            [
                {"numerator": "1", "denominator": "1"},
                {"numerator": "2", "denominator": "1"},
            ],
        ],
    }
    gaussian_task = {
        "kind": "matrix",
        "operation": "trace",
        "field": "Q(i)",
        "left": [
            [
                {
                    "real": {"numerator": "1", "denominator": "1"},
                    "imag": {"numerator": "1", "denominator": "1"},
                },
                {
                    "real": {"numerator": "0", "denominator": "1"},
                    "imag": {"numerator": "0", "denominator": "1"},
                },
            ],
            [
                {
                    "real": {"numerator": "0", "denominator": "1"},
                    "imag": {"numerator": "0", "denominator": "1"},
                },
                {
                    "real": {"numerator": "3", "denominator": "1"},
                    "imag": {"numerator": "-1", "denominator": "1"},
                },
            ],
        ],
    }
    return {
        "runtime_health": runtime.health(),
        "demonstrations": [
            {"name": "exact rational expression", "response": runtime.compute(scalar_task)},
            {"name": "exact matrix multiplication", "response": runtime.compute(matrix_task)},
            {"name": "exact Q(i) matrix trace", "response": runtime.compute(gaussian_task)},
            {
                "name": "proof-object v2 dual verification",
                "response": runtime.verify_proof_object(_demo_proof_object()),
            },
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sirm-core")
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo_parser = subparsers.add_parser(
        "demo", help="run deterministic exact-computation examples"
    )
    demo_parser.add_argument(
        "--json", action="store_true", help="emit the complete demonstration as JSON"
    )

    serve_parser = subparsers.add_parser(
        "serve", help="start the HTTP API, dashboard, and persistent audit ledger"
    )
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8765)
    serve_parser.add_argument(
        "--audit-db",
        type=Path,
        default=None,
        help="SQLite audit path (default: SIRM_AUDIT_DB or the per-user state directory)",
    )
    serve_parser.add_argument(
        "--store-payloads",
        action="store_true",
        help="store request JSON as well as digests; use only with an explicit data policy",
    )

    verify_parser = subparsers.add_parser(
        "verify-proof", help="verify a canonical ARITHION proof-object v2 file"
    )
    verify_parser.add_argument("path", type=Path)

    audit_parser = subparsers.add_parser(
        "audit", help="verify or export the persistent audit ledger"
    )
    audit_subparsers = audit_parser.add_subparsers(
        dest="audit_action", required=True
    )
    audit_verify_parser = audit_subparsers.add_parser(
        "verify", help="verify the SQLite integrity and complete hash chain"
    )
    audit_verify_parser.add_argument("--db", type=Path, required=True)
    audit_export_parser = audit_subparsers.add_parser(
        "export", help="export a verified ledger to a new JSONL file"
    )
    audit_export_parser.add_argument("--db", type=Path, required=True)
    audit_export_parser.add_argument("--output", type=Path, required=True)
    audit_backup_parser = audit_subparsers.add_parser(
        "backup", help="create a verified SQLite backup in a new directory"
    )
    audit_backup_parser.add_argument("--db", type=Path, required=True)
    audit_backup_parser.add_argument("--output-dir", type=Path, required=True)
    audit_backup_parser.add_argument("--key-file", type=Path, default=None)
    audit_verify_backup_parser = audit_subparsers.add_parser(
        "verify-backup", help="verify a backup manifest, database, and hash chain"
    )
    audit_verify_backup_parser.add_argument("--backup-dir", type=Path, required=True)
    audit_verify_backup_parser.add_argument("--key-file", type=Path, default=None)
    audit_restore_parser = audit_subparsers.add_parser(
        "restore", help="restore a verified backup to a new database path"
    )
    audit_restore_parser.add_argument("--backup-dir", type=Path, required=True)
    audit_restore_parser.add_argument("--to", type=Path, required=True)
    audit_restore_parser.add_argument("--key-file", type=Path, default=None)

    benchmark_parser = subparsers.add_parser(
        "benchmark", help="run the versioned exactness and adversarial benchmark corpus"
    )
    benchmark_parser.add_argument(
        "--corpus",
        type=Path,
        default=Path("benchmarks/corpus-v1.json"),
        help="versioned benchmark corpus JSON",
    )
    benchmark_parser.add_argument(
        "--repeats", type=int, default=2, help="number of deterministic repetitions per case"
    )
    benchmark_parser.add_argument(
        "--output", type=Path, default=None, help="write the JSON report to a new file"
    )

    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            payload = demo_payload()
            if args.json:
                print(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2))
            else:
                print("SIRM-Core deterministic demonstration")
                for item in payload["demonstrations"]:
                    response = item["response"]
                    print(f"\n{item['name']}: {response['status']}")
                    shown = response["result"] if "result" in response else response["evidence"]
                    print(json.dumps(shown, ensure_ascii=False, indent=2))
                    for event in response["trace"]:
                        print(
                            f"  {event['sequence']:02d} "
                            f"{event['stage']}: {event['detail']}"
                        )
            return 0

        if args.command == "serve":
            if not 1 <= args.port <= 65535:
                raise ValueError("port must be between 1 and 65535")
            serve(
                args.host,
                args.port,
                audit_db=args.audit_db,
                store_payloads=args.store_payloads,
            )
            return 0

        if args.command == "verify-proof":
            proof_text = args.path.read_text(encoding="utf-8")
            response = SIRMRuntime().verify_proof_object(proof_text)
            print(json.dumps(response, ensure_ascii=False, sort_keys=True, indent=2))
            return 0

        if args.command == "benchmark":
            report = run_benchmark(args.corpus, repeats=args.repeats)
            rendered = json.dumps(
                report, ensure_ascii=False, sort_keys=True, indent=2
            )
            print(rendered)
            if args.output is not None:
                write_report(report, args.output)
            return 0 if report["status"] == "PASS" else 2

        if args.command == "audit":
            # Verification/export must open even a damaged ledger so that the
            # CLI can report the integrity failure instead of masking it.
            if args.audit_action == "verify-backup":
                report = AuditStore.verify_backup(
                    args.backup_dir, key_file=args.key_file
                )
                print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
                return 0
            if args.audit_action == "restore":
                report = AuditStore.restore_backup(
                    args.backup_dir, args.to, key_file=args.key_file
                )
                print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
                return 0
            store = AuditStore(args.db, create=False, verify_on_open=False)
            if args.audit_action == "backup":
                report = store.create_backup(
                    args.output_dir, key_file=args.key_file
                )
                print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
                return 0
            if args.audit_action == "verify":
                report = store.verify()
                print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
                return 0 if report["valid"] else 2
            if args.audit_action == "export":
                count = store.export_jsonl(args.output)
                print(json.dumps({"exported_entries": count, "output": str(args.output)}))
                return 0

    except (RuntimeRejected, OSError, ValueError, RuntimeError) as exc:
        print(f"SIRM-Core error: {exc}", file=sys.stderr)
        return 2
    return 2
