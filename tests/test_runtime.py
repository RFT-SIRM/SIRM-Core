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



def _scalar_task(expression):
    return {"kind": "scalar-expression", "field": "Q", "expression": expression}


def _nested_negation(depth):
    node = {"op": "q", "numerator": "1", "denominator": "1"}
    for _ in range(depth):
        node = {"op": "neg", "value": node}
    return node


def _balanced_sum(leaf_count):
    if leaf_count == 1:
        return {"op": "q", "numerator": "1", "denominator": "1"}
    midpoint = leaf_count // 2
    return {
        "op": "add",
        "left": _balanced_sum(midpoint),
        "right": _balanced_sum(leaf_count - midpoint),
    }


def test_expression_depth_limit_accepts_boundary_and_rejects_one_over():
    runtime = SIRMRuntime()
    response = runtime.compute(_scalar_task(_nested_negation(64)))
    assert response["result"]["value"] == q(1)

    with pytest.raises(RuntimeRejected) as captured:
        runtime.compute(_scalar_task(_nested_negation(65)))

    assert captured.value.code == "EXPRESSION_DEPTH_EXCEEDED"


def test_expression_node_limit_accepts_boundary_and_rejects_one_over():
    runtime = SIRMRuntime()
    # A full binary tree with 1,024 leaves has 2,047 nodes. The outer
    # negation makes this exactly 2,048 nodes.
    response = runtime.compute(
        _scalar_task({"op": "neg", "value": _balanced_sum(1024)})
    )
    assert response["result"]["value"] == q(-1024)

    # A full binary tree with 1,025 leaves has 2,049 nodes.
    with pytest.raises(RuntimeRejected) as captured:
        runtime.compute(_scalar_task(_balanced_sum(1025)))

    assert captured.value.code == "EXPRESSION_NODE_LIMIT_EXCEEDED"


@pytest.mark.parametrize(
    ("rows", "columns", "message"),
    [
        (33, 1, "matrix dimensions must be between 1 and 32"),
        (16, 17, "matrix contains more than 256 scalar entries"),
    ],
)
def test_matrix_dimension_and_cell_limits_are_enforced(rows, columns, message):
    matrix = [[q(1) for _ in range(columns)] for _ in range(rows)]
    task = {
        "kind": "matrix",
        "operation": "add",
        "field": "Q",
        "left": matrix,
        "right": matrix,
    }

    with pytest.raises(RuntimeRejected, match=message):
        SIRMRuntime().compute(task)


def test_canonical_task_byte_limit_is_enforced_before_contract_execution():
    task = _scalar_task({"op": "q", "numerator": "1", "denominator": "1"})
    task["padding"] = "x" * (2 * 1024 * 1024 + 1)

    with pytest.raises(RuntimeRejected, match="request limit"):
        SIRMRuntime().compute(task)


def test_deep_in_process_task_is_rejected_by_expression_depth_limit():
    expression = _nested_negation(1500)

    with pytest.raises(RuntimeRejected) as captured:
        SIRMRuntime().compute(_scalar_task(expression))

    assert captured.value.code in {
        "INVALID_CONTRACT",
        "EXPRESSION_DEPTH_EXCEEDED",
    }
    if captured.value.code == "INVALID_CONTRACT":
        assert "canonical JSON data" in str(captured.value)


def test_serializer_recursion_error_becomes_structured_contract_rejection(monkeypatch):
    import sirm_core.runtime as runtime_module

    def raise_recursion_error(*args, **kwargs):
        raise RecursionError("simulated serializer recursion overflow")

    monkeypatch.setattr(runtime_module.json, "dumps", raise_recursion_error)

    task = _scalar_task({"op": "q", "numerator": "1", "denominator": "1"})
    with pytest.raises(RuntimeRejected) as captured:
        SIRMRuntime().compute(task)

    assert captured.value.code == "INVALID_CONTRACT"
    assert "canonical JSON data" in str(captured.value)
