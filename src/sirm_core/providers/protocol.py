# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2026 Evgeny Zaprudnov
# Change Date: 2030-12-25
# Change License: GPL-2.0-or-later

"""Provider-neutral interface for future model adapters."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class ProviderRequest:
    """A normalized model request independent of any vendor API."""

    system_instruction: str
    user_content: str
    tools: tuple[dict[str, Any], ...] = ()
    max_output_tokens: int = 4096


@dataclass(frozen=True)
class ProviderToolCall:
    """A proposed tool invocation; it is not executed by the provider adapter."""

    call_id: str
    name: str
    arguments_json: str


@dataclass(frozen=True)
class ProviderResponse:
    """Normalized provider output returned to the SIRM runtime."""

    text: str
    tool_calls: tuple[ProviderToolCall, ...] = ()
    provider_request_id: str | None = None


class ModelProvider(Protocol):
    """Interface implemented by a concrete OpenAI, Anthropic, or local adapter."""

    name: str

    def complete(self, request: ProviderRequest) -> ProviderResponse:
        """Return model output and proposed tool calls without executing them."""
        ...
