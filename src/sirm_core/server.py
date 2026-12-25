# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""Loopback-first HTTP API, local dashboard, and persistent audit integration."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
import hashlib
import json
from pathlib import Path
import uuid
from typing import Any
from urllib.parse import urlsplit

from sirm_core.audit import AuditStore, default_audit_path
from sirm_core.capabilities import capability_document
from sirm_core.contracts import ContractError, MAX_TASK_BYTES
from sirm_core.runtime import RuntimeRejected, SIRMRuntime

MAX_HTTP_BODY = MAX_TASK_BYTES + 64 * 1024


class ProtocolError(ValueError):
    """Malformed HTTP/JSON protocol input with machine-readable diagnostics."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "INVALID_REQUEST",
        path: str | None = None,
        phase: str = "request_parsing",
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.path = path
        self.phase = phase
        self.retryable = retryable


def _reject_float(_: str) -> None:
    raise ProtocolError(
        "JSON floating-point numbers are not accepted",
        code="FLOATING_POINT_FORBIDDEN",
        phase="json_parsing",
    )


def _reject_constant(value: str) -> None:
    raise ProtocolError(
        f"non-standard JSON constant {value!r} is forbidden",
        code="NONSTANDARD_JSON_CONSTANT",
        phase="json_parsing",
    )


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolError(
                f"duplicate JSON object key {key!r}",
                code="DUPLICATE_JSON_KEY",
                path=key,
                phase="json_parsing",
            )
        result[key] = value
    return result


def _json_loads(raw: bytes) -> Any:
    try:
        return json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_unique_object,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except ProtocolError:
        raise
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise ProtocolError(
            f"invalid UTF-8 JSON request: {exc}",
            code="INVALID_JSON",
            phase="json_parsing",
        ) from exc


def _json_response(status: int, body: dict[str, Any]) -> tuple[int, bytes, str]:
    payload = json.dumps(
        body, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2
    ).encode("utf-8")
    return status, payload, "application/json; charset=utf-8"


def _error_detail(
    *,
    code: str,
    message: str,
    phase: str,
    path: str | None = None,
    retryable: bool = False,
    capability_id: str | None = None,
) -> dict[str, Any]:
    detail: dict[str, Any] = {
        "code": code,
        "message": message,
        "path": path,
        "phase": phase,
        "retryable": retryable,
    }
    if capability_id is not None:
        detail["capability_id"] = capability_id
    return detail


def _protocol_error_response(
    status_code: int,
    status: str,
    message: str,
    *,
    code: str,
    phase: str,
    path: str | None = None,
    retryable: bool = False,
) -> tuple[int, bytes, str]:
    return _json_response(
        status_code,
        {
            "status": status,
            "error": message,
            "error_detail": _error_detail(
                code=code,
                message=message,
                phase=phase,
                path=path,
                retryable=retryable,
            ),
        },
    )


def _request_operation(path: str, body: Any) -> str:
    clean_path = urlsplit(path).path
    if clean_path == "/v1/verify/proof-object-v2":
        return "verify:proof-object-v2"
    if clean_path == "/v1/compute":
        if isinstance(body, dict):
            if body.get("kind") == "matrix":
                return f"matrix:{body.get('operation', 'unknown')}"
            if body.get("kind") == "scalar-expression":
                return "scalar-expression"
        return "compute"
    return f"http:{clean_path}"


def _audit_response(
    runtime: SIRMRuntime,
    path: str,
    raw_body: bytes,
    request_body: Any | None,
    response: tuple[int, bytes, str],
) -> tuple[int, bytes, str]:
    """Persist a request outcome before returning it to the HTTP client."""
    store = getattr(runtime, "audit_store", None)
    if store is None:
        return response

    status_code, payload, content_type = response
    if not content_type.lower().startswith("application/json"):
        return response
    try:
        response_body = json.loads(payload)
        if request_body is None:
            request_bytes = raw_body
        else:
            request_bytes = json.dumps(
                request_body,
                ensure_ascii=False,
                allow_nan=False,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        request_sha256 = hashlib.sha256(request_bytes).hexdigest()
        trace = response_body.get("trace", [])
        if not isinstance(trace, list):
            trace = []
        evidence = response_body.get("evidence")
        evidence_label = (
            evidence.get("label") if isinstance(evidence, dict) else None
        )
        engine = getattr(runtime.adapter, "engine_metadata", {})
        store.append(
            run_id=str(response_body.get("run_id") or uuid.uuid4()),
            operation=_request_operation(path, request_body),
            outcome=str(response_body.get("status") or f"HTTP_{status_code}"),
            evidence_label=evidence_label,
            request_sha256=request_sha256,
            response=response_body,
            trace=trace,
            engine=engine,
            request_payload=request_body,
        )
    except Exception:
        # A configured ledger is a mandatory part of the response path. Do not
        # return a successful result when its corresponding audit write failed.
        return _protocol_error_response(
            503,
            "REJECTED",
            "audit persistence failed; the result was not released",
            code="AUDIT_PERSISTENCE_FAILED",
            phase="audit_persistence",
            retryable=True,
        )
    return response


def dispatch_get(path: str, runtime: SIRMRuntime) -> tuple[int, bytes, str]:
    clean_path = urlsplit(path).path
    if clean_path in {"/", "/ui"}:
        html = files("sirm_core").joinpath("ui/index.html").read_bytes()
        return 200, html, "text/html; charset=utf-8"
    if clean_path == "/v1/health":
        health = runtime.health()
        store = getattr(runtime, "audit_store", None)
        if store is not None:
            health["audit"] = store.status()
        return _json_response(200, health)
    if clean_path == "/v1/capabilities":
        return _json_response(
            200,
            capability_document(runtime.adapter.engine_metadata),
        )
    return _protocol_error_response(
        404,
        "NOT_FOUND",
        "unknown endpoint",
        code="ENDPOINT_NOT_FOUND",
        phase="routing",
        path=clean_path,
    )


def dispatch_post(
    path: str, raw_body: bytes, runtime: SIRMRuntime
) -> tuple[int, bytes, str]:
    clean_path = urlsplit(path).path

    def finish(
        result: tuple[int, bytes, str], request_body: Any | None = None
    ) -> tuple[int, bytes, str]:
        return _audit_response(runtime, path, raw_body, request_body, result)

    if len(raw_body) > MAX_HTTP_BODY:
        return finish(
            _protocol_error_response(
                413,
                "REJECTED",
                "HTTP request body exceeds size limit",
                code="HTTP_BODY_LIMIT_EXCEEDED",
                phase="request_parsing",
            )
        )
    try:
        body = _json_loads(raw_body)
    except ProtocolError as exc:
        return finish(
            _protocol_error_response(
                400,
                "REJECTED",
                str(exc),
                code=exc.code,
                phase=exc.phase,
                path=exc.path,
                retryable=exc.retryable,
            )
        )

    try:
        if clean_path == "/v1/compute":
            result = runtime.compute(body)
            return finish(_json_response(200, result), body)
        if clean_path == "/v1/verify/proof-object-v2":
            if not isinstance(body, dict) or set(body) != {"proof_object"}:
                raise ContractError(
                    "verification request must contain exactly 'proof_object'",
                    code="OBJECT_FIELD_MISMATCH",
                    path="body",
                )
            result = runtime.verify_proof_object(body["proof_object"])
            return finish(_json_response(200, result), body)
        return finish(
            _protocol_error_response(
                404,
                "NOT_FOUND",
                "unknown endpoint",
                code="ENDPOINT_NOT_FOUND",
                phase="routing",
                path=clean_path,
            ),
            body,
        )
    except RuntimeRejected as exc:
        detail = _error_detail(
            code=exc.code,
            message=str(exc),
            phase=exc.phase,
            path=exc.path,
            retryable=exc.retryable,
            capability_id=exc.capability_id,
        )
        result = _json_response(
            422,
            {
                "run_id": exc.run_id,
                "status": exc.status,
                # Retain the original error envelope for existing API clients.
                "error": {"code": exc.code, "message": str(exc)},
                "error_detail": detail,
                "trace": exc.trace,
            },
        )
        return finish(result, body)
    except ContractError as exc:
        return finish(
            _protocol_error_response(
                400,
                "REJECTED",
                str(exc),
                code=exc.code,
                phase=exc.phase,
                path=exc.path,
                retryable=exc.retryable,
            ),
            body,
        )


def create_handler(runtime: SIRMRuntime):
    class SIRMRequestHandler(BaseHTTPRequestHandler):
        server_version = "SIRM-Core"
        sys_version = ""

        def _write(self, result: tuple[int, bytes, str]) -> None:
            status, payload, content_type = result
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self) -> None:
            self._write(dispatch_get(self.path, runtime))

        def do_POST(self) -> None:
            content_type = self.headers.get("Content-Type", "")
            if not content_type.lower().startswith("application/json"):
                result = _protocol_error_response(
                    415,
                    "REJECTED",
                    "Content-Type must be application/json",
                    code="UNSUPPORTED_MEDIA_TYPE",
                    phase="request_parsing",
                    path="Content-Type",
                )
                self._write(_audit_response(runtime, self.path, b"", None, result))
                return
            body = b""
            try:
                length_text = self.headers.get("Content-Length")
                if length_text is None:
                    raise ProtocolError(
                        "Content-Length is required",
                        code="CONTENT_LENGTH_REQUIRED",
                        path="Content-Length",
                    )
                try:
                    length = int(length_text)
                except ValueError as exc:
                    raise ProtocolError(
                        "Content-Length must be an integer",
                        code="INVALID_CONTENT_LENGTH",
                        path="Content-Length",
                    ) from exc
                if length < 0 or length > MAX_HTTP_BODY:
                    result = _protocol_error_response(
                        413,
                        "REJECTED",
                        "HTTP request body exceeds size limit",
                        code="HTTP_BODY_LIMIT_EXCEEDED",
                        phase="request_parsing",
                    )
                    self._write(_audit_response(runtime, self.path, b"", None, result))
                    return
                body = self.rfile.read(length)
                if len(body) != length:
                    raise ProtocolError(
                        "request body ended before Content-Length",
                        code="INCOMPLETE_REQUEST_BODY",
                        phase="request_parsing",
                    )
                self._write(dispatch_post(self.path, body, runtime))
            except ProtocolError as exc:
                result = _protocol_error_response(
                    400,
                    "REJECTED",
                    str(exc),
                    code=exc.code,
                    phase=exc.phase,
                    path=exc.path,
                    retryable=exc.retryable,
                )
                self._write(_audit_response(runtime, self.path, body, None, result))
            except OSError as exc:
                result = _protocol_error_response(
                    400,
                    "REJECTED",
                    str(exc),
                    code="HTTP_IO_ERROR",
                    phase="request_read",
                )
                self._write(_audit_response(runtime, self.path, body, None, result))

        def log_message(self, format: str, *args: Any) -> None:
            print("HTTP:", format % args)

    return SIRMRequestHandler


def serve(
    host: str = "127.0.0.1",
    port: int = 8765,
    *,
    audit_db: str | Path | None = None,
    store_payloads: bool = False,
) -> None:
    if host not in {"127.0.0.1", "::1", "localhost"}:
        raise ValueError(
            "remote binding is not implemented in v0.1; the service has no "
            "authentication or tenant isolation and must remain on loopback"
        )
    audit_path = Path(audit_db).expanduser() if audit_db is not None else default_audit_path()
    audit_store = AuditStore(audit_path, store_payloads=store_payloads)
    runtime = SIRMRuntime()
    runtime.audit_store = audit_store
    server = ThreadingHTTPServer((host, port), create_handler(runtime))
    print(f"SIRM-Core API: http://{host}:{port}/v1/health")
    print(f"SIRM-Core capabilities: http://{host}:{port}/v1/capabilities")
    print(f"SIRM-Core dashboard: http://{host}:{port}/")
    print("Audit ledger: enabled (request payload capture is " + ("enabled" if store_payloads else "disabled") + ").")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
