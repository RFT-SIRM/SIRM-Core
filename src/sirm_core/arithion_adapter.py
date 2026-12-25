# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""Narrow adapter to the pinned ARITHION v0.2.1 public APIs."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from fractions import Fraction
from typing import Any

from arithion.core import (
    Add,
    GAUSSIAN_RAT,
    Mul,
    RAT,
    Trace,
    evaluate,
    gaussian,
    infer,
    matrix,
    rational,
)
from arithion.domains.gaussian import GaussianRational
from arithion.domains.matrix import Matrix

from sirm_core.capabilities import (
    is_unavailable_matrix_operation,
    is_unavailable_scalar_operation,
)
from sirm_core.contracts import (
    UnsupportedCapabilityError,
    parse_integer_text,
    ContractError,
    NodeBudget,
    exact_object,
    parse_rational,
    rational_payload,
    MAX_MATRIX_DIMENSION,
    MAX_MATRIX_CELLS,
)

ARITHION_VERSION = "0.2.1"
ARITHION_COMMIT = "57f6454d4caecd32f795beae703561c881d8bdf8"


class EngineCompatibilityError(RuntimeError):
    """The installed ARITHION distribution does not match the pinned release."""


def installed_arithion_version() -> str:
    try:
        return version("arithion-core")
    except PackageNotFoundError:
        return "not-installed"


class ArithionAdapter:
    """Builds only documented, type-checked ARITHION computations."""

    def __init__(self, require_pinned_version: bool = True) -> None:
        self.version = installed_arithion_version()
        if require_pinned_version and self.version != ARITHION_VERSION:
            raise EngineCompatibilityError(
                "SIRM-Core requires arithion-core 0.2.1; "
                f"found {self.version!r}"
            )

    @property
    def engine_metadata(self) -> dict[str, str]:
        return {
            "name": "ARITHION",
            "version": self.version,
            "pinned_version": ARITHION_VERSION,
            "commit": ARITHION_COMMIT,
        }

    def compute(self, task: Any) -> tuple[dict[str, Any], dict[str, Any]]:
        if not isinstance(task, dict):
            raise ContractError("task must be a JSON object")
        kind = task.get("kind")
        if kind == "scalar-expression":
            return self._compute_scalar(task)
        if kind == "matrix":
            return self._compute_matrix(task)
        raise ContractError(
            "unsupported task kind; expected 'scalar-expression' or 'matrix'"
        )

    def _compute_scalar(
        self, task: dict[str, Any]
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        exact_object(task, {"kind", "field", "expression"}, "task")
        field = task["field"]
        if field not in {"Q", "Q(i)"}:
            raise ContractError("scalar field must be 'Q' or 'Q(i)'")
        budget = NodeBudget()
        term = self._build_scalar_term(task["expression"], field, budget, 0)
        inferred = infer(term)
        expected = RAT if field == "Q" else GAUSSIAN_RAT
        if inferred != expected:
            raise ContractError("expression type does not match the requested field")
        value = evaluate(term)
        result = self._format_scalar(value, field)
        return (
            {"field": field, "value": result},
            {"inferred_type": "Rat" if field == "Q" else "GaussianRat"},
        )

    def _build_scalar_term(
        self, node: Any, field: str, budget: NodeBudget, depth: int
    ):
        budget.visit(depth)
        if not isinstance(node, dict) or not isinstance(node.get("op"), str):
            raise ContractError("each expression node must be a tagged object")
        operation = node["op"]

        if operation == "q":
            exact_object(node, {"op", "numerator", "denominator"}, "q node")
            value = parse_rational(
                {"numerator": node["numerator"], "denominator": node["denominator"]},
                "q node",
            )
            if field == "Q":
                return rational(value)
            return gaussian(GaussianRational(value, 0))

        if operation == "gq":
            if field != "Q(i)":
                raise ContractError("gq constants are permitted only over Q(i)")
            exact_object(node, {"op", "real", "imag"}, "gq node")
            real = parse_rational(node["real"], "gq.real")
            imag = parse_rational(node["imag"], "gq.imag")
            return gaussian(GaussianRational(real, imag))

        if operation in {"add", "sub", "mul"}:
            exact_object(node, {"op", "left", "right"}, f"{operation} node")
            left = self._build_scalar_term(node["left"], field, budget, depth + 1)
            right = self._build_scalar_term(node["right"], field, budget, depth + 1)
            if operation == "add":
                return Add(left, right)
            if operation == "mul":
                return Mul(left, right)
            minus_one = rational(-1) if field == "Q" else gaussian(GaussianRational(-1))
            return Add(left, Mul(minus_one, right))

        if operation == "div" and is_unavailable_scalar_operation(operation):
            exact_object(node, {"op", "left", "right"}, "div node")
            left = self._build_scalar_term(node["left"], field, budget, depth + 1)
            right = self._build_scalar_term(node["right"], field, budget, depth + 1)
            expected = RAT if field == "Q" else GAUSSIAN_RAT
            if infer(left) != expected or infer(right) != expected:
                raise ContractError(
                    "division operands must belong to the requested scalar field",
                    code="SCALAR_TYPE_MISMATCH",
                    path="expression",
                )
            raise UnsupportedCapabilityError(
                f"scalar operation {operation!r} is not implemented in this build",
                f"scalar-expression:{operation}",
            )

        if operation == "pow_int" and is_unavailable_scalar_operation(operation):
            exact_object(node, {"op", "base", "exponent"}, "pow_int node")
            base = self._build_scalar_term(node["base"], field, budget, depth + 1)
            exponent = parse_integer_text(node["exponent"], "expression.exponent")
            if infer(base) != (RAT if field == "Q" else GAUSSIAN_RAT):
                raise ContractError(
                    "power base must belong to the requested scalar field",
                    code="SCALAR_TYPE_MISMATCH",
                    path="expression.base",
                )
            if abs(exponent) > 10000:
                raise ContractError(
                    "integer exponent exceeds the reserved operation limit",
                    code="EXPONENT_LIMIT_EXCEEDED",
                    path="expression.exponent",
                )
            raise UnsupportedCapabilityError(
                "integer powers are not implemented in this build",
                "scalar-expression:pow_int",
            )

        if operation == "neg":
            exact_object(node, {"op", "value"}, "neg node")
            value = self._build_scalar_term(node["value"], field, budget, depth + 1)
            minus_one = rational(-1) if field == "Q" else gaussian(GaussianRational(-1))
            return Mul(minus_one, value)

        raise ContractError(
            f"unsupported scalar expression operation {operation!r}"
        )

    def _compute_matrix(
        self, task: dict[str, Any]
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        if not isinstance(task.get("operation"), str):
            raise ContractError("matrix task requires an operation")
        operation = task["operation"]
        expected_fields = (
            {"kind", "operation", "field", "left"}
            if operation in {"trace", "det"}
            else {"kind", "operation", "field", "left", "right"}
        )
        exact_object(task, expected_fields, "matrix task")
        field = task["field"]
        if field not in {"Q", "Q(i)"}:
            raise ContractError("matrix field must be 'Q' or 'Q(i)'")
        left_value = self._parse_matrix(task["left"], field, "left")
        left_term = matrix(left_value, RAT if field == "Q" else GAUSSIAN_RAT)

        if operation == "trace":
            term = Trace(left_term)
        elif operation == "det" and is_unavailable_matrix_operation(operation):
            if left_value.shape[0] != left_value.shape[1]:
                raise ContractError(
                    "determinant requires a square matrix",
                    code="MATRIX_SHAPE_MISMATCH",
                    path="left",
                )
            raise UnsupportedCapabilityError(
                "matrix determinant is not implemented in this build",
                "matrix:det",
            )
        elif operation in {"add", "multiply", "commutator"}:
            right_value = self._parse_matrix(task["right"], field, "right")
            if operation == "commutator" and (
                left_value.shape != right_value.shape
                or left_value.shape[0] != left_value.shape[1]
            ):
                raise ContractError(
                    "commutator requires square matrices of identical shape",
                    code="MATRIX_SHAPE_MISMATCH",
                    path="right",
                )
            right_term = matrix(
                right_value, RAT if field == "Q" else GAUSSIAN_RAT
            )
            if operation == "commutator" and is_unavailable_matrix_operation(operation):
                raise UnsupportedCapabilityError(
                    "matrix commutator is not implemented in this build",
                    "matrix:commutator",
                )
            term = Add(left_term, right_term) if operation == "add" else Mul(
                left_term, right_term
            )
        else:
            raise ContractError(
                "matrix operation must be 'add', 'multiply', or 'trace'",
                code="UNRECOGNIZED_MATRIX_OPERATION",
                path="operation",
            )

        inferred = infer(term)
        value = evaluate(term)
        result = self._format_matrix_or_scalar(value, field)
        return (
            {"field": field, "operation": operation, "value": result},
            {"inferred_type": repr(inferred)},
        )

    def _parse_matrix(self, rows: Any, field: str, where: str) -> Matrix:
        if not isinstance(rows, list) or not rows:
            raise ContractError(f"matrix {where} must contain at least one row")
        if len(rows) > MAX_MATRIX_DIMENSION or any(not isinstance(row, list) or not row for row in rows):
            raise ContractError("matrix dimensions must be between 1 and 32")
        width = len(rows[0])
        if width > MAX_MATRIX_DIMENSION or any(len(row) != width for row in rows):
            raise ContractError("matrix rows must be non-empty and have equal length")
        if len(rows) * width > MAX_MATRIX_CELLS:
            raise ContractError("matrix contains more than 256 scalar entries")

        parsed = []
        for row_index, row in enumerate(rows):
            parsed_row = []
            for column_index, entry in enumerate(row):
                location = f"{where}[{row_index}][{column_index}]"
                if field == "Q":
                    parsed_row.append(parse_rational(entry, location))
                else:
                    pair = exact_object(entry, {"real", "imag"}, location)
                    parsed_row.append(
                        GaussianRational(
                            parse_rational(pair["real"], f"{location}.real"),
                            parse_rational(pair["imag"], f"{location}.imag"),
                        )
                    )
            parsed.append(parsed_row)
        return Matrix(parsed)

    def _format_scalar(self, value: Any, field: str) -> dict[str, Any]:
        if field == "Q" and isinstance(value, Fraction):
            return rational_payload(value)
        if field == "Q(i)" and isinstance(value, GaussianRational):
            return {
                "real": rational_payload(value.real),
                "imag": rational_payload(value.imag),
            }
        raise TypeError(
            f"ARITHION returned unexpected scalar type {type(value).__name__}"
        )

    def _format_matrix_or_scalar(self, value: Any, field: str) -> dict[str, Any]:
        if isinstance(value, Matrix):
            return {
                "shape": list(value.shape),
                "rows": [
                    [self._format_scalar(cell, field) for cell in row]
                    for row in value.data
                ],
            }
        return self._format_scalar(value, field)
