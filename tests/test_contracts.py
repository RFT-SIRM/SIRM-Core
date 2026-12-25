# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

from fractions import Fraction

import pytest

from sirm_core.contracts import MAX_INTEGER_DIGITS, ContractError, parse_rational


def test_parse_canonical_rational():
    assert parse_rational(
        {"numerator": "-7", "denominator": "12"}
    ) == Fraction(-7, 12)


@pytest.mark.parametrize(
    "value",
    [
        {"numerator": "2", "denominator": "4"},
        {"numerator": "+1", "denominator": "2"},
        {"numerator": "01", "denominator": "2"},
        {"numerator": "1", "denominator": "0"},
        {"numerator": "1", "denominator": "-2"},
        {"numerator": 1, "denominator": "2"},
        {"numerator": "1", "denominator": "2", "extra": "x"},
    ],
)
def test_reject_noncanonical_rational(value):
    with pytest.raises(ContractError):
        parse_rational(value)



def test_rational_integer_digit_limit_accepts_boundary_and_rejects_one_over():
    at_limit = {"numerator": "9" * MAX_INTEGER_DIGITS, "denominator": "1"}
    assert parse_rational(at_limit).numerator > 0

    over_limit = {
        "numerator": "9" * (MAX_INTEGER_DIGITS + 1),
        "denominator": "1",
    }
    with pytest.raises(ContractError) as captured:
        parse_rational(over_limit)

    assert captured.value.code == "INTEGER_LIMIT_EXCEEDED"
