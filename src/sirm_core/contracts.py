# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""Strict task contracts and exact scalar decoding."""

from __future__ import annotations

import re
from fractions import Fraction
from typing import Any

MAX_INTEGER_DIGITS = 4096
MAX_EXPRESSION_DEPTH = 64
MAX_EXPRESSION_NODES = 2048
MAX_MATRIX_DIMENSION = 32
MAX_MATRIX_CELLS = 256
MAX_TASK_BYTES = 2 * 1024 * 1024

_INTEGER_TEXT = re.compile(r"(?:0|-[1-9][0-9]*|[1-9][0-9]*)\Z")


class ContractError(ValueError):
    """A request violates the published SIRM-Core task contract."""


def exact_object(value: Any, fields: set[str], where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ContractError(f"{where} must be a JSON object")
    actual = set(value)
    if actual != fields:
        missing = sorted(fields - actual)
        unknown = sorted(actual - fields)
        raise ContractError(
            f"{where} field mismatch (missing={missing}, unknown={unknown})"
        )
    return value


def parse_integer_text(value: Any, where: str) -> int:
    if not isinstance(value, str) or _INTEGER_TEXT.fullmatch(value) is None:
        raise ContractError(f"{where} must be a canonical decimal integer string")
    digits = value[1:] if value.startswith("-") else value
    if len(digits) > MAX_INTEGER_DIGITS:
        raise ContractError(f"{where} exceeds {MAX_INTEGER_DIGITS} digits")
    return int(value)


def parse_rational(value: Any, where: str = "rational") -> Fraction:
    obj = exact_object(value, {"numerator", "denominator"}, where)
    numerator = parse_integer_text(obj["numerator"], f"{where}.numerator")
    denominator = parse_integer_text(obj["denominator"], f"{where}.denominator")
    if denominator <= 0:
        raise ContractError(f"{where}.denominator must be positive")
    result = Fraction(numerator, denominator)
    if result.numerator != numerator or result.denominator != denominator:
        raise ContractError(f"{where} must be reduced and canonical")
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
                f"expression depth exceeds {MAX_EXPRESSION_DEPTH}"
            )
        self.nodes += 1
        if self.nodes > MAX_EXPRESSION_NODES:
            raise ContractError(
                f"expression node count exceeds {MAX_EXPRESSION_NODES}"
            )
