# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

from fractions import Fraction

import pytest

from sirm_core.contracts import ContractError, parse_rational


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
