# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

import pytest

from sirm_core.capabilities import (
    capabilities,
    capability_document,
    health_capability_ids,
)
from sirm_core.runtime import RuntimeRejected, SIRMRuntime


def q(value):
    return {"numerator": str(value), "denominator": "1"}


def test_capability_inventory_contains_only_implemented_operations():
    records = capabilities()
    identifiers = {item.identifier for item in records}

    assert len(records) == 9
    assert "scalar-expression:Q" in identifiers
    assert "scalar-expression:Q(i)" in identifiers
    assert "matrix:det:Q" not in identifiers
    assert "matrix:commutator:Q" not in identifiers
    assert (
        "proof-object-v2:primary-and-independent-verification"
        in identifiers
    )


def test_health_capabilities_are_derived_from_registry():
    assert SIRMRuntime().health()["capabilities"] == health_capability_ids()


def test_capability_document_is_versioned_and_contains_limits():
    document = capability_document(SIRMRuntime().adapter.engine_metadata)

    assert document["schema_version"] == 1
    assert document["arithion"]["version"] == "0.2.1"
    assert document["resource_limits"]["matrix_entries"] == 256
    assert document["resource_limits"]["canonical_task_bytes"] == 2 * 1024 * 1024
    assert all(isinstance(item["operations"], list) for item in document["capabilities"])


@pytest.mark.parametrize(
    ("task", "capability_id"),
    [
        (
            {
                "kind": "scalar-expression",
                "field": "Q",
                "expression": {
                    "op": "div",
                    "left": {"op": "q", "numerator": "1", "denominator": "2"},
                    "right": {"op": "q", "numerator": "3", "denominator": "4"},
                },
            },
            "scalar-expression:div",
        ),
        (
            {
                "kind": "scalar-expression",
                "field": "Q(i)",
                "expression": {
                    "op": "pow_int",
                    "base": {
                        "op": "gq",
                        "real": q(1),
                        "imag": q(1),
                    },
                    "exponent": "-2",
                },
            },
            "scalar-expression:pow_int",
        ),
        (
            {
                "kind": "matrix",
                "operation": "det",
                "field": "Q",
                "left": [[q(1), q(2)], [q(3), q(4)]],
            },
            "matrix:det",
        ),
        (
            {
                "kind": "matrix",
                "operation": "commutator",
                "field": "Q",
                "left": [[q(1), q(2)], [q(3), q(4)]],
                "right": [[q(0), q(1)], [q(2), q(3)]],
            },
            "matrix:commutator",
        ),
    ],
)
def test_reserved_operations_return_unsupported_not_computed(task, capability_id):
    with pytest.raises(RuntimeRejected) as captured:
        SIRMRuntime().compute(task)

    assert captured.value.status == "UNSUPPORTED"
    assert captured.value.code == "CAPABILITY_UNAVAILABLE"
    assert captured.value.capability_id == capability_id
    assert captured.value.retryable is False


def test_unknown_expression_operation_remains_a_rejection():
    task = {
        "kind": "scalar-expression",
        "field": "Q",
        "expression": {"op": "eval", "source": "1+1"},
    }

    with pytest.raises(RuntimeRejected) as captured:
        SIRMRuntime().compute(task)

    assert captured.value.status == "REJECTED"
    assert captured.value.code != "CAPABILITY_UNAVAILABLE"
