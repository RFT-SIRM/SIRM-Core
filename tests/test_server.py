# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

import json

from sirm_core.runtime import SIRMRuntime
from sirm_core.server import MAX_HTTP_BODY, dispatch_get, dispatch_post


def test_health_endpoint_reports_pinned_engine():
    status, payload, content_type = dispatch_get("/v1/health", SIRMRuntime())
    assert status == 200
    assert content_type.startswith("application/json")
    data = json.loads(payload)
    assert data["status"] == "READY"
    assert data["arithion"]["version"] == "0.2.1"


def test_capabilities_endpoint_exposes_implemented_inventory():
    status, payload, content_type = dispatch_get("/v1/capabilities", SIRMRuntime())
    assert status == 200
    assert content_type.startswith("application/json")
    data = json.loads(payload)
    assert data["schema_version"] == 1
    assert data["arithion"]["version"] == "0.2.1"
    identifiers = {item["id"] for item in data["capabilities"]}
    assert "matrix:trace:Q(i)" in identifiers
    assert "matrix:det:Q" not in identifiers


def test_unsupported_operation_has_structured_error_without_success_label():
    body = {
        "kind": "matrix",
        "operation": "det",
        "field": "Q",
        "left": [[{"numerator": "1", "denominator": "1"}]],
    }
    status, payload, _ = dispatch_post(
        "/v1/compute",
        json.dumps(body).encode("utf-8"),
        SIRMRuntime(),
    )
    data = json.loads(payload)
    assert status == 422
    assert data["status"] == "UNSUPPORTED"
    assert data["error_detail"]["code"] == "CAPABILITY_UNAVAILABLE"
    assert data["error_detail"]["capability_id"] == "matrix:det"
    assert data["error_detail"]["phase"] == "capability_resolution"
    assert data["error_detail"]["retryable"] is False
    assert data["trace"][-1]["status"] == "UNSUPPORTED"


def test_dashboard_is_served_from_package():
    status, payload, content_type = dispatch_get("/", SIRMRuntime())
    assert status == 200
    assert content_type.startswith("text/html")
    assert b"SIRM-Core" in payload
    assert b"/v1/compute" in payload


def test_compute_endpoint_returns_execution_trace():
    body = {
        "kind": "scalar-expression",
        "field": "Q",
        "expression": {"op": "q", "numerator": "7", "denominator": "9"},
    }
    status, payload, _ = dispatch_post(
        "/v1/compute",
        json.dumps(body).encode("utf-8"),
        SIRMRuntime(),
    )
    data = json.loads(payload)
    assert status == 200
    assert data["status"] == "EXACT_COMPUTATION"
    assert data["result"]["value"] == {
        "numerator": "7",
        "denominator": "9",
    }
    assert data["trace"]


def test_duplicate_json_keys_are_rejected():
    status, payload, _ = dispatch_post(
        "/v1/compute",
        b'{"kind":"scalar-expression","kind":"matrix"}',
        SIRMRuntime(),
    )
    assert status == 400
    assert json.loads(payload)["status"] == "REJECTED"


def test_json_floats_are_rejected():
    status, payload, _ = dispatch_post(
        "/v1/compute",
        b'{"kind":"scalar-expression","field":"Q","expression":{"op":"q","numerator":"1","denominator":"1"},"unused":1.25}',
        SIRMRuntime(),
    )
    assert status == 400
    data = json.loads(payload)
    assert "floating-point" in data["error"]
    assert data["error_detail"]["code"] == "FLOATING_POINT_FORBIDDEN"
    assert data["error_detail"]["phase"] == "json_parsing"
    assert data["error_detail"]["retryable"] is False


def test_unknown_endpoint_returns_404():
    status, payload, _ = dispatch_post(
        "/v1/unknown", b"{}", SIRMRuntime()
    )
    assert status == 404
    assert json.loads(payload)["status"] == "NOT_FOUND"



def test_server_refuses_remote_binding():
    from sirm_core.server import serve
    import pytest

    with pytest.raises(ValueError, match="remote binding is disabled in this build"):
        serve("0.0.0.0", 8765)


def test_large_json_integer_is_rejected_as_protocol_error():
    raw = b'{"unused":' + (b"9" * 5000) + b"}"
    status, payload, _ = dispatch_post(
        "/v1/compute", raw, SIRMRuntime()
    )
    assert status == 400
    data = json.loads(payload)
    assert data["status"] == "REJECTED"
    assert "invalid UTF-8 JSON request" in data["error"]



def test_http_body_limit_returns_payload_too_large():
    raw = b" " * (MAX_HTTP_BODY + 1)

    status, payload, _ = dispatch_post("/v1/compute", raw, SIRMRuntime())

    assert status == 413
    data = json.loads(payload)
    assert data["status"] == "REJECTED"
    assert data["error_detail"]["code"] == "HTTP_BODY_LIMIT_EXCEEDED"


def test_deep_json_is_rejected_by_expression_depth_limit():
    nested = (
        b'{"op":"neg","value":' * 1200
        + b'{"op":"q","numerator":"1","denominator":"1"}'
        + b"}" * 1200
    )
    raw = (
        b'{"kind":"scalar-expression","field":"Q","expression":'
        + nested
        + b"}"
    )

    status, payload, _ = dispatch_post("/v1/compute", raw, SIRMRuntime())

    assert status in {400, 422}
    data = json.loads(payload)
    assert data["status"] == "REJECTED"
    if status == 400:
        # Some supported Python runtimes reject the nesting in the JSON parser.
        assert data["error_detail"]["code"] == "INVALID_JSON"
    elif status == 422:
        # Others parse it and then reject it at the AST depth budget.
        assert data["error_detail"]["code"] == "EXPRESSION_DEPTH_EXCEEDED"
    else:
        assert data["error_detail"]["code"] == "EXPRESSION_DEPTH_EXCEEDED"
