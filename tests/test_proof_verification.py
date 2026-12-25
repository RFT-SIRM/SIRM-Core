# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

import json

import pytest

from arithion.core.proof_kernel_v2 import (
    Assume,
    Equality,
    Normalize,
    ProofContext,
    QAdd,
    QConst,
    QVar,
    Rational,
    Trans,
)
from arithion.core.proof_object_v2 import dumps_proof

from sirm_core.runtime import RuntimeRejected, SIRMRuntime


def conditional_proof_object():
    context = ProofContext(
        variables=("x", "y"),
        assumptions=(
            Equality(QVar(0), QVar(1)),
            Equality(QVar(1), QConst(Rational(3))),
        ),
    )
    proof = Trans(Assume(0), Assume(1))
    return dumps_proof(context, proof).decode("utf-8")


def test_conditional_proof_requires_both_verifiers_and_keeps_assumptions():
    response = SIRMRuntime().verify_proof_object(conditional_proof_object())
    assert response["status"] == "CONDITIONALLY_KERNEL_CHECKED"
    assert response["evidence"]["assumption_count"] == 2
    assert response["evidence"]["primary_checker"] == "ACCEPTED"
    assert response["evidence"]["independent_verifier"] == "ACCEPTED"
    assert response["evidence"]["assumptions_proved"] is False
    assert response["evidence"]["digest_is_signature"] is False


def test_modified_proof_object_is_rejected():
    document = json.loads(conditional_proof_object())
    document["sha256"] = "0" * 64
    tampered = json.dumps(
        document, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    with pytest.raises(RuntimeRejected):
        SIRMRuntime().verify_proof_object(tampered)


def test_non_string_proof_object_is_rejected():
    with pytest.raises(RuntimeRejected, match="canonical JSON string"):
        SIRMRuntime().verify_proof_object({"not": "a string"})



def test_unconditional_proof_gets_unconditional_kernel_label():
    context = ProofContext()
    proof = Normalize(
        QAdd(
            QConst(Rational(1, 6)),
            QConst(Rational(1, 6)),
        ),
        QConst(Rational(1, 3)),
        Rational(1, 3),
    )
    proof_object = dumps_proof(context, proof).decode("utf-8")
    response = SIRMRuntime().verify_proof_object(proof_object)

    assert response["status"] == "KERNEL_CHECKED"
    assert response["evidence"]["assumption_count"] == 0
    assert response["evidence"]["primary_checker"] == "ACCEPTED"
    assert response["evidence"]["independent_verifier"] == "ACCEPTED"



def test_proof_object_byte_limit_is_enforced_before_decoding():
    oversized = "x" * (2 * 1024 * 1024 + 1)

    with pytest.raises(RuntimeRejected, match="proof object exceeds 2 MiB"):
        SIRMRuntime().verify_proof_object(oversized)
