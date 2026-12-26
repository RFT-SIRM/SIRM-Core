# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""Strict task contracts, exact scalar decoding, and structured failures."""

from __future__ import annotations

from fractions import Fraction
from typing import Any

MAX_INTEGER_DIGITS = 4096
MAX_EXPRESSION_DEPTH = 64
MAX_EXPRESSION_NODES = 2048
MAX_MATRIX_DIMENSION = 32
MAX_MATRIX_CELLS = 256
MAX_TASK_BYTES = 2 * 1024 * 1024


class ContractError(ValueError):
    """A request violates the published SIRM-Core task contract."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "INVALID_CONTRACT",
        path: str | None = None,
        phase: str = "contract_validation",
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.path = path
        self.phase = phase
        self.retryable = retryable


class UnsupportedCapabilityError(ContractError):
    """A well-formed request asks for an operation not implemented by this build."""

    def __init__(self, message: str, capability_id: str) -> None:
        super().__init__(
            message,
            code="CAPABILITY_UNAVAILABLE",
            phase="capability_resolution",
            retryable=False,
        )
        self.capability_id = capability_id
        self.status = "UNSUPPORTED"


def exact_object(value: Any, fields: set[str], where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ContractError(
            f"{where} must be a JSON object",
            code="INVALID_OBJECT_TYPE",
            path=where,
        )
    actual = set(value)
    if actual != fields:
        missing = sorted(fields - actual)
        unknown = sorted(actual - fields)
        raise ContractError(
            f"{where} field mismatch (missing={missing}, unknown={unknown})",
            code="OBJECT_FIELD_MISMATCH",
            path=where,
        )
    return value


def parse_integer_text(value: Any, where: str) -> int:
    if not isinstance(value, str):
        raise ContractError(
            f"{where} must be a canonical decimal integer string",
            code="INVALID_INTEGER_ENCODING",
            path=where,
        )

    negative = value.startswith("-")
    digit_count = len(value) - (1 if negative else 0)
    if digit_count > MAX_INTEGER_DIGITS:
        raise ContractError(
            f"{where} exceeds {MAX_INTEGER_DIGITS} digits",
            code="INTEGER_LIMIT_EXCEEDED",
            path=where,
        )

    digits = value[1:] if negative else value
    if (
        not digits
        or any(char < "0" or char > "9" for char in digits)
        or (digits[0] == "0" and (len(digits) > 1 or negative))
    ):
        raise ContractError(
            f"{where} must be a canonical decimal integer string",
            code="INVALID_INTEGER_ENCODING",
            path=where,
        )
    return int(value)


def parse_rational(value: Any, where: str = "rational") -> Fraction:
    obj = exact_object(value, {"numerator", "denominator"}, where)
    numerator = parse_integer_text(obj["numerator"], f"{where}.numerator")
    denominator = parse_integer_text(obj["denominator"], f"{where}.denominator")
    if denominator <= 0:
        raise ContractError(
            f"{where}.denominator must be positive",
            code="INVALID_RATIONAL_DENOMINATOR",
            path=f"{where}.denominator",
        )
    result = Fraction(numerator, denominator)
    if result.numerator != numerator or result.denominator != denominator:
        raise ContractError(
            f"{where} must be reduced and canonical",
            code="NONCANONICAL_RATIONAL",
            path=where,
        )
    return result


def rational_payload(value: Fraction) -> dict[str, str]:
    if not isinstance(value, Fraction):
        raise TypeError("rational output must be fractions.Fraction")
    return {
        "numerator": str(value.numerator),
        "denominator": str(value.denominator),
    }


class NodeBudget:
    """Bounds recursive expression construction before invoking the engine."""

    def __init__(self) -> None:
        self.nodes = 0

    def visit(self, depth: int) -> None:
        if depth > MAX_EXPRESSION_DEPTH:
            raise ContractError(
                f"expression depth exceeds {MAX_EXPRESSION_DEPTH}",
                code="EXPRESSION_DEPTH_EXCEEDED",
                path="expression",
            )
        self.nodes += 1
        if self.nodes > MAX_EXPRESSION_NODES:
            raise ContractError(
                f"expression node count exceeds {MAX_EXPRESSION_NODES}",
                code="EXPRESSION_NODE_LIMIT_EXCEEDED",
                path="expression",
            )
