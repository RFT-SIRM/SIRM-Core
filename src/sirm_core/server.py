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

from sirm_core.contracts import ContractError, MAX_TASK_BYTES
from sirm_core.runtime import RuntimeRejected, SIRMRuntime

MAX_HTTP_BODY = MAX_TASK_BYTES + 64 * 1024


class ProtocolError(ValueError):
    """Malformed HTTP/JSON protocol input."""


def _reject_float(_: str) -> None:
    raise ProtocolError("JSON floating-point numbers are not accepted")


def _reject_constant(value: str) -> None:
    raise ProtocolError(f"non-standard JSON constant {value!r} is forbidden")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolError(f"duplicate JSON object key {key!r}")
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
        raise ProtocolError(f"invalid UTF-8 JSON request: {exc}") from exc


def _json_response(status: int, body: dict[str, Any]) -> tuple[int, bytes, str]:
    payload = json.dumps(
        body, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2
    ).encode("utf-8")
    return status, payload, "application/json; charset=utf-8"


def dispatch_get(path: str, runtime: SIRMRuntime) -> tuple[int, bytes, str]:
    clean_path = urlsplit(path).path
    if clean_path in {"/", "/ui"}:
        html = files("sirm_core").joinpath("ui/index.html").read_bytes()
        return 200, html, "text/html; charset=utf-8"
    if clean_path == "/v1/health":
        return _json_response(200, runtime.health())
    return _json_response(404, {"status": "NOT_FOUND", "error": "unknown endpoint"})


def dispatch_post(
    path: str, raw_body: bytes, runtime: SIRMRuntime
) -> tuple[int, bytes, str]:
    clean_path = urlsplit(path).path
    if len(raw_body) > MAX_HTTP_BODY:
        return _json_response(
            413,
            {"status": "REJECTED", "error": "HTTP request body exceeds size limit"},
        )
    try:
        body = _json_loads(raw_body)
    except ProtocolError as exc:
        return _json_response(
            400, {"status": "REJECTED", "error": str(exc)}
        )

    try:
        if clean_path == "/v1/compute":
            result = runtime.compute(body)
            return _json_response(200, result)
        if clean_path == "/v1/verify/proof-object-v2":
            if not isinstance(body, dict) or set(body) != {"proof_object"}:
                raise ContractError(
                    "verification request must contain exactly 'proof_object'"
                )
            result = runtime.verify_proof_object(body["proof_object"])
            return _json_response(200, result)
        return _json_response(
            404, {"status": "NOT_FOUND", "error": "unknown endpoint"}
        )
    except RuntimeRejected as exc:
        return _json_response(
            422,
            {
                "run_id": exc.run_id,
                "status": "REJECTED",
                "error": {"code": exc.code, "message": str(exc)},
                "trace": exc.trace,
            },
        )
    except ContractError as exc:
        return _json_response(
            400, {"status": "REJECTED", "error": str(exc)}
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
                    _json_response(
                        415,
                        {
                            "status": "REJECTED",
                            "error": "Content-Type must be application/json",
                        },
                    )
                )
                return
            try:
                length_text = self.headers.get("Content-Length")
                if length_text is None:
                    raise ProtocolError("Content-Length is required")
                length = int(length_text)
                if length < 0 or length > MAX_HTTP_BODY:
                    self._write(
                        _json_response(
                            413,
                            {
                                "status": "REJECTED",
                                "error": "HTTP request body exceeds size limit",
                            },
                        )
                    )
                    return
                body = self.rfile.read(length)
                if len(body) != length:
                    raise ProtocolError("request body ended before Content-Length")
                self._write(dispatch_post(self.path, body, runtime))
            except (ValueError, OSError) as exc:
                self._write(
                    _json_response(400, {"status": "REJECTED", "error": str(exc)})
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
    print(f"SIRM-Core dashboard: http://{host}:{port}/")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
