# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""SIRM-Core execution and evidence-verification runtime."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import time
import uuid
from typing import Any

from arithion.core.independent_proof_verifier_v2 import verify_proof_bytes
from arithion.core.proof_object_v2 import loads_proof

from sirm_core.arithion_adapter import ArithionAdapter
from sirm_core.capabilities import health_capability_ids
from sirm_core.contracts import (
    MAX_TASK_BYTES,
    ContractError,
    UnsupportedCapabilityError,
)


class RuntimeRejected(ValueError):
    """A task or proof object was rejected before a result could be accepted."""

    def __init__(
        self,
        message: str,
        run_id: str,
        trace: list[dict[str, Any]],
        code: str = "REQUEST_REJECTED",
        *,
        path: str | None = None,
        phase: str = "execution",
        retryable: bool = False,
        status: str = "REJECTED",
        capability_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.run_id = run_id
        self.trace = trace
        self.code = code
        self.path = path
        self.phase = phase
        self.retryable = retryable
        self.status = status
        self.capability_id = capability_id


def canonical_json_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError) as exc:
        raise ContractError(f"request is not canonical JSON data: {exc}") from exc


class SIRMRuntime:
    """Runs the supported exact task fragment and records auditable stages."""

    def __init__(self, adapter: ArithionAdapter | None = None) -> None:
        self.adapter = adapter or ArithionAdapter()

    @staticmethod
    def _event(
        trace: list[dict[str, Any]], stage: str, detail: str, status: str = "PASS"
    ) -> None:
        trace.append(
            {
                "sequence": len(trace) + 1,
                "stage": stage,
                "status": status,
                "detail": detail,
                "time_utc": datetime.now(timezone.utc).isoformat(),
            }
        )

    def health(self) -> dict[str, Any]:
        return {
            "service": "SIRM-Core",
            "status": "READY",
            "arithion": self.adapter.engine_metadata,
            "capabilities": health_capability_ids(),
            "provider_adapters": "NOT_CONFIGURED",
        }

    def compute(self, task: Any) -> dict[str, Any]:
        run_id = str(uuid.uuid4())
        trace: list[dict[str, Any]] = []
        start = time.perf_counter()
        try:
            self._event(trace, "request_received", "Mathematical task received.")
            raw = canonical_json_bytes(task)
            if len(raw) > MAX_TASK_BYTES:
                raise ContractError(
                    f"task exceeds the {MAX_TASK_BYTES}-byte request limit"
                )
            if not isinstance(task, dict):
                raise ContractError("task must be a JSON object")
            self._event(
                trace,
                "contract_validated",
                "Request is bounded JSON with an explicit task kind.",
            )
            self._event(
                trace,
                "arithion_adapter",
                "Building a typed operation using the pinned ARITHION API.",
            )
            result, metadata = self.adapter.compute(task)
            self._event(
                trace,
                "type_check",
                f"ARITHION inferred {metadata['inferred_type']}.",
            )
            self._event(
                trace,
                "exact_execution",
                "ARITHION evaluated the typed operation in its exact scalar domain.",
            )
            digest = hashlib.sha256(raw).hexdigest()
            elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
            self._event(
                trace,
                "result_emitted",
                "Exact finite computation completed; no proof claim is implied.",
            )
            return {
                "run_id": run_id,
                "status": "EXACT_COMPUTATION",
                "request_sha256": digest,
                "engine": self.adapter.engine_metadata,
                "result": result,
                "evidence": {
                    "label": "EXACT_COMPUTATION",
                    "meaning": (
                        "A supported finite operation was evaluated using exact "
                        "ARITHION arithmetic. This is not a universal theorem."
                    ),
                },
                "elapsed_ms": elapsed_ms,
                "trace": trace,
            }
        except UnsupportedCapabilityError as exc:
            self._event(trace, "capability_unavailable", str(exc), "UNSUPPORTED")
            raise RuntimeRejected(
                str(exc),
                run_id,
                trace,
                exc.code,
                path=exc.path,
                phase=exc.phase,
                retryable=exc.retryable,
                status="UNSUPPORTED",
                capability_id=exc.capability_id,
            ) from exc
        except ContractError as exc:
            self._event(trace, "request_rejected", str(exc), "REJECTED")
            raise RuntimeRejected(
                str(exc),
                run_id,
                trace,
                exc.code,
                path=exc.path,
                phase=exc.phase,
                retryable=exc.retryable,
            ) from exc
        except (TypeError, ValueError, ZeroDivisionError) as exc:
            self._event(trace, "request_rejected", str(exc), "REJECTED")
            raise RuntimeRejected(
                str(exc),
                run_id,
                trace,
                "TYPE_OR_ENGINE_REJECTION",
                phase="type_check_or_execution",
            ) from exc

    def verify_proof_object(self, proof_object: Any) -> dict[str, Any]:
        run_id = str(uuid.uuid4())
        trace: list[dict[str, Any]] = []
        start = time.perf_counter()
        try:
            self._event(trace, "proof_received", "Proof-object v2 received.")
            if not isinstance(proof_object, str):
                raise ContractError("proof_object must be a canonical JSON string")
            raw = proof_object.encode("utf-8")
            if len(raw) > 2 * 1024 * 1024:
                raise ContractError("proof object exceeds 2 MiB")
            self._event(
                trace,
                "format_validation",
                "Proof-object byte size is within the v2 limit.",
            )
            primary = loads_proof(raw)
            self._event(
                trace,
                "primary_kernel",
                "ARITHION primary decoder and Q-equality v0.2 kernel accepted the object.",
            )
            independent = verify_proof_bytes(raw)
            self._event(
                trace,
                "independent_verifier",
                "Independent Fraction-based verifier accepted the same bytes.",
            )
            if (
                primary.kernel_id != independent.kernel
                or primary.digest_sha256 != independent.digest_sha256
                or primary.is_conditional != independent.is_conditional
            ):
                raise RuntimeError(
                    "primary and independent verification results disagree"
                )
            conditional = primary.is_conditional
            evidence_label = (
                "CONDITIONALLY_KERNEL_CHECKED" if conditional else "KERNEL_CHECKED"
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
            self._event(
                trace,
                "evidence_classified",
                (
                    "The accepted derivation retains its non-empty assumption context."
                    if conditional
                    else "The accepted derivation has an empty assumption context."
                ),
            )
            return {
                "run_id": run_id,
                "status": evidence_label,
                "engine": self.adapter.engine_metadata,
                "evidence": {
                    "label": evidence_label,
                    "kernel": primary.kernel_id,
                    "digest_sha256": primary.digest_sha256,
                    "variable_count": len(primary.context.variables),
                    "assumption_count": len(primary.context.assumptions),
                    "primary_checker": "ACCEPTED",
                    "independent_verifier": "ACCEPTED",
                    "assumptions_proved": False,
                    "digest_is_signature": False,
                },
                "elapsed_ms": elapsed_ms,
                "trace": trace,
            }
        except ContractError as exc:
            self._event(trace, "proof_rejected", str(exc), "REJECTED")
            raise RuntimeRejected(
                str(exc),
                run_id,
                trace,
                "PROOF_REJECTED",
                path=exc.path,
                phase=exc.phase,
                retryable=exc.retryable,
            ) from exc
        except (TypeError, ValueError, UnicodeEncodeError) as exc:
            self._event(trace, "proof_rejected", str(exc), "REJECTED")
            raise RuntimeRejected(
                str(exc),
                run_id,
                trace,
                "PROOF_REJECTED",
                phase="proof_verification",
            ) from exc
        except RuntimeError as exc:
            self._event(trace, "verifier_disagreement", str(exc), "REJECTED")
            raise RuntimeRejected(
                str(exc), run_id, trace, "VERIFIER_DISAGREEMENT"
            ) from exc
