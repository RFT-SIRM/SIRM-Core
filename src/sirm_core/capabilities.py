# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""Single source of truth for implemented SIRM-Core capabilities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Capability:
    """A capability that is implemented and exposed by this runtime."""

    identifier: str
    task_kind: str
    operations: tuple[str, ...]
    scalar_field: str | None
    input_contract: str
    output_contract: str
    evidence_class: str
    verification: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.identifier,
            "task_kind": self.task_kind,
            "operations": list(self.operations),
            "scalar_field": self.scalar_field,
            "input_contract": self.input_contract,
            "output_contract": self.output_contract,
            "evidence_class": self.evidence_class,
            "verification": self.verification,
        }


_SCALAR_OPERATIONS = ("add", "sub", "mul", "neg")
_MATRIX_OPERATIONS = ("add", "multiply", "trace")
_SCALAR_FIELDS = ("Q", "Q(i)")

_CAPABILITIES: tuple[Capability, ...] = tuple(
    Capability(
        identifier=f"scalar-expression:{field}",
        task_kind="scalar-expression",
        operations=_SCALAR_OPERATIONS,
        scalar_field=field,
        input_contract=(
            "Tagged scalar AST; canonical rational string components; "
            "gq constants only for Q(i)"
        ),
        output_contract="Canonical exact scalar payload",
        evidence_class="EXACT_COMPUTATION",
        verification="ARITHION typed inference followed by exact evaluation",
    )
    for field in _SCALAR_FIELDS
) + tuple(
    Capability(
        identifier=f"matrix:{operation}:{field}",
        task_kind="matrix",
        operations=(operation,),
        scalar_field=field,
        input_contract=(
            "Non-empty rectangular matrix with canonical exact scalar entries"
        ),
        output_contract=(
            "Exact scalar payload for trace; shape-preserving matrix payload "
            "for add and multiply"
        ),
        evidence_class="EXACT_COMPUTATION",
        verification="ARITHION matrix type inference followed by exact evaluation",
    )
    for field in _SCALAR_FIELDS
    for operation in _MATRIX_OPERATIONS
) + (
    Capability(
        identifier="proof-object-v2:primary-and-independent-verification",
        task_kind="proof-object-v2",
        operations=("verify",),
        scalar_field="Q",
        input_contract="Canonical ARITHION proof-object v2 UTF-8 JSON bytes",
        output_contract="Kernel identity, digest, assumption counts, and checker results",
        evidence_class="KERNEL_CHECKED or CONDITIONALLY_KERNEL_CHECKED",
        verification=(
            "ARITHION primary decoder/kernel and independent Fraction-based "
            "verifier over the same bytes"
        ),
    ),
)

_RESOURCE_LIMITS = {
    "canonical_task_bytes": 2 * 1024 * 1024,
    "rational_integer_digits": 4096,
    "scalar_expression_depth": 64,
    "scalar_expression_nodes": 2048,
    "matrix_dimension": 32,
    "matrix_entries": 256,
    "proof_object_bytes": 2 * 1024 * 1024,
}

# Operations in the next mathematical expansion are deliberately recognized
# as unavailable, so clients can distinguish them from malformed requests.
_UNAVAILABLE_SCALAR_OPERATIONS = frozenset({"div", "pow_int"})
_UNAVAILABLE_MATRIX_OPERATIONS = frozenset({"det", "commutator"})


def capabilities() -> tuple[Capability, ...]:
    """Return the immutable implemented capability inventory."""
    return _CAPABILITIES


def health_capability_ids() -> list[str]:
    """Return compact capability identifiers for the existing health response."""
    return [item.identifier for item in _CAPABILITIES]


def capability_document(engine: dict[str, str]) -> dict[str, Any]:
    """Return the public, machine-readable capability document."""
    return {
        "service": "SIRM-Core",
        "schema_version": 1,
        "arithion": dict(engine),
        "resource_limits": dict(_RESOURCE_LIMITS),
        "capabilities": [item.as_dict() for item in _CAPABILITIES],
    }


def is_unavailable_scalar_operation(operation: str) -> bool:
    return operation in _UNAVAILABLE_SCALAR_OPERATIONS


def is_unavailable_matrix_operation(operation: str) -> bool:
    return operation in _UNAVAILABLE_MATRIX_OPERATIONS
