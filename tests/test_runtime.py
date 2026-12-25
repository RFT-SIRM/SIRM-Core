# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

from fractions import Fraction

import pytest

from sirm_core.runtime import RuntimeRejected, SIRMRuntime


def q(numerator, denominator="1"):
    return {"numerator": str(numerator), "denominator": str(denominator)}


def test_exact_rational_expression_uses_arithion():
    task = {
        "kind": "scalar-expression",
        "field": "Q",
        "expression": {
            "op": "add",
            "left": {"op": "q", "numerator": "1", "denominator": "3"},
            "right": {"op": "q", "numerator": "2", "denominator": "5"},
        },
    }
    response = SIRMRuntime().compute(task)
    assert response["status"] == "EXACT_COMPUTATION"
    assert response["result"]["value"] == {
        "numerator": "11",
        "denominator": "15",
    }
    assert response["engine"]["version"] == "0.2.1"
    assert [event["stage"] for event in response["trace"]] == [
        "request_received",
        "contract_validated",
        "arithion_adapter",
        "type_check",
        "exact_execution",
        "result_emitted",
    ]


def test_exact_matrix_multiplication():
    task = {
        "kind": "matrix",
        "operation": "multiply",
        "field": "Q",
        "left": [[q(1), q(2)], [q(3), q(4)]],
        "right": [[q(2), q(0)], [q(1), q(2)]],
    }
    response = SIRMRuntime().compute(task)
    assert response["result"]["value"]["shape"] == [2, 2]
    assert response["result"]["value"]["rows"] == [
        [q(4), q(4)],
        [q(10), q(8)],
    ]


def test_exact_gaussian_matrix_trace():
    zero = {"real": q(0), "imag": q(0)}
    task = {
        "kind": "matrix",
        "operation": "trace",
        "field": "Q(i)",
        "left": [
            [{"real": q(1), "imag": q(1)}, zero],
            [zero, {"real": q(3), "imag": q(-1)}],
        ],
    }
    response = SIRMRuntime().compute(task)
    assert response["result"]["value"] == {
        "real": q(4),
        "imag": q(0),
    }


def test_matrix_shape_mismatch_is_rejected_by_type_checker():
    task = {
        "kind": "matrix",
        "operation": "multiply",
        "field": "Q",
        "left": [[q(1), q(2)]],
        "right": [[q(1), q(2)]],
    }
    with pytest.raises(RuntimeRejected, match="dimensions"):
        SIRMRuntime().compute(task)


def test_unknown_task_field_is_rejected():
    task = {
        "kind": "scalar-expression",
        "field": "Q",
        "expression": {"op": "q", "numerator": "1", "denominator": "1"},
        "execute_python": "open('/tmp/file','w')",
    }
    with pytest.raises(RuntimeRejected, match="field mismatch"):
        SIRMRuntime().compute(task)


def test_unknown_expression_operation_is_rejected():
    task = {
        "kind": "scalar-expression",
        "field": "Q",
        "expression": {"op": "eval", "source": "1+1"},
    }
    with pytest.raises(RuntimeRejected, match="unsupported scalar expression"):
        SIRMRuntime().compute(task)



def test_exact_gaussian_scalar_expression():
    task = {
        "kind": "scalar-expression",
        "field": "Q(i)",
        "expression": {
            "op": "gq",
            "real": q(1, 2),
            "imag": q(3, 4),
        },
    }
    response = SIRMRuntime().compute(task)
    assert response["status"] == "EXACT_COMPUTATION"
    assert response["result"]["value"] == {
        "real": q(1, 2),
        "imag": q(3, 4),
    }


def test_exact_matrix_addition():
    task = {
        "kind": "matrix",
        "operation": "add",
        "field": "Q",
        "left": [[q(1, 3), q(1, 2)]],
        "right": [[q(2, 3), q(1, 2)]],
    }
    response = SIRMRuntime().compute(task)
    assert response["result"]["value"]["rows"] == [[q(1), q(1)]]


def test_scalar_subtraction_is_exact():
    task = {
        "kind": "scalar-expression",
        "field": "Q",
        "expression": {
            "op": "sub",
            "left": {"op": "q", "numerator": "3", "denominator": "4"},
            "right": {"op": "q", "numerator": "1", "denominator": "2"},
        },
    }
    response = SIRMRuntime().compute(task)
    assert response["result"]["value"] == q(1, 4)
