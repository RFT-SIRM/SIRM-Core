# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""Loopback-first HTTP API and local dashboard."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
import json
from typing import Any
from urllib.parse import urlsplit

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


def dispatch_get(path: str, runtime: SIRMRuntime) -> tuple[int, bytes, str]:
    clean_path = urlsplit(path).path
    if clean_path in {"/", "/ui"}:
        html = files("sirm_core").joinpath("ui/index.html").read_bytes()
        return 200, html, "text/html; charset=utf-8"
    if clean_path == "/v1/health":
        return _json_response(200, runtime.health())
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
    if len(raw_body) > MAX_HTTP_BODY:
        return _protocol_error_response(
            413,
            "REJECTED",
            "HTTP request body exceeds size limit",
            code="HTTP_BODY_LIMIT_EXCEEDED",
            phase="request_parsing",
        )
    try:
        body = _json_loads(raw_body)
    except ProtocolError as exc:
        return _protocol_error_response(
            400,
            "REJECTED",
            str(exc),
            code=exc.code,
            phase=exc.phase,
            path=exc.path,
            retryable=exc.retryable,
        )

    try:
        if clean_path == "/v1/compute":
            result = runtime.compute(body)
            return _json_response(200, result)
        if clean_path == "/v1/verify/proof-object-v2":
            if not isinstance(body, dict) or set(body) != {"proof_object"}:
                raise ContractError(
                    "verification request must contain exactly 'proof_object'",
                    code="OBJECT_FIELD_MISMATCH",
                    path="body",
                )
            result = runtime.verify_proof_object(body["proof_object"])
            return _json_response(200, result)
        return _protocol_error_response(
            404,
            "NOT_FOUND",
            "unknown endpoint",
            code="ENDPOINT_NOT_FOUND",
            phase="routing",
            path=clean_path,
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
        return _json_response(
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
    except ContractError as exc:
        return _protocol_error_response(
            400,
            "REJECTED",
            str(exc),
            code=exc.code,
            phase=exc.phase,
            path=exc.path,
            retryable=exc.retryable,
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
                self._write(
                    _protocol_error_response(
                        415,
                        "REJECTED",
                        "Content-Type must be application/json",
                        code="UNSUPPORTED_MEDIA_TYPE",
                        phase="request_parsing",
                        path="Content-Type",
                    )
                )
                return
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
                    self._write(
                        _protocol_error_response(
                            413,
                            "REJECTED",
                            "HTTP request body exceeds size limit",
                            code="HTTP_BODY_LIMIT_EXCEEDED",
                            phase="request_parsing",
                        )
                    )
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
                self._write(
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
            except OSError as exc:
                self._write(
                    _protocol_error_response(
                        400,
                        "REJECTED",
                        str(exc),
                        code="HTTP_IO_ERROR",
                        phase="request_read",
                    )
                )

        def log_message(self, format: str, *args: Any) -> None:
            print("HTTP:", format % args)

    return SIRMRequestHandler


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    if host not in {"127.0.0.1", "::1", "localhost"}:
        raise ValueError(
            "remote binding is not implemented in v0.1; the service has no "
            "authentication or tenant isolation and must remain on loopback"
        )
    runtime = SIRMRuntime()
    server = ThreadingHTTPServer((host, port), create_handler(runtime))
    print(f"SIRM-Core API: http://{host}:{port}/v1/health")
    print(f"SIRM-Core capabilities: http://{host}:{port}/v1/capabilities")
    print(f"SIRM-Core dashboard: http://{host}:{port}/")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
