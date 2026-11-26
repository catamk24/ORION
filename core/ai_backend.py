"""Provider-neutral AI backend contracts and the built-in Ollama adapter.

The ORION application talks to this module through ``AIBackend``. Provider
protocol details, HTTP, and Ollama's NDJSON format stay inside
``OllamaBackend``. No OpenJarvis dependency is required.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator, Protocol, Sequence

import requests
from core.debug import debug_print


@dataclass(frozen=True)
class AIRequest:
    messages: Sequence[dict[str, Any]]
    model: str
    options: dict[str, Any] = field(default_factory=dict)
    tools: Sequence[dict[str, Any]] = field(default_factory=tuple)


@dataclass(frozen=True)
class AIToolCall:
    name: str
    arguments: dict[str, Any]
    call_id: str = ""


@dataclass(frozen=True)
class AIResponse:
    content: str = ""
    tool_calls: Sequence[AIToolCall] = field(default_factory=tuple)
    raw: dict[str, Any] = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class AIStreamChunk:
    content: str = ""
    tool_calls: Sequence[AIToolCall] = field(default_factory=tuple)
    done: bool = False


class AIBackend(Protocol):
    """Synchronous provider contract, matching ORION's current UI loop."""

    def stream(self, request: AIRequest) -> Iterator[str]:
        """Yield text chunks in display order."""

    def stream_chat(self, request: AIRequest) -> Iterator[AIStreamChunk]:
        """Yield text and complete tool calls for ORION's agent loop."""

    def complete(self, request: AIRequest) -> AIResponse:
        """Return one response, optionally containing structured tool calls."""


class AIBackendError(Exception):
    """Base exception translated to a user-facing message by ``core.ai``."""


class BackendConnectionError(AIBackendError):
    pass


class BackendTimeoutError(AIBackendError):
    pass


class BackendRequestError(AIBackendError):
    pass


class BackendResponseError(AIBackendError):
    pass


def _http_error_detail(error: requests.exceptions.HTTPError) -> str:
    """Keep provider rejection details useful while bounding displayed output."""
    response = error.response
    if response is None:
        return str(error)[:400]
    detail = ""
    try:
        payload = response.json()
        if isinstance(payload, dict):
            detail = str(payload.get("error", ""))
    except (ValueError, TypeError):
        pass
    if not detail:
        detail = (response.text or "").strip()
    if not detail:
        detail = str(error)
    return f"HTTP {response.status_code}: {detail[:400]}"


class OllamaBackend:
    """Adapter for Ollama's local ``/api/chat`` endpoint."""

    def __init__(
        self,
        host: str = "http://localhost:11434",
        connect_timeout: float = 10,
        read_timeout: float = 120,
    ) -> None:
        self.host = host.rstrip("/")
        self.timeout = (connect_timeout, read_timeout)

    def _payload(self, request: AIRequest, stream: bool) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": request.model,
            "messages": list(request.messages),
            "stream": stream,
            "options": dict(request.options),
        }
        if request.tools:
            payload["tools"] = list(request.tools)
        return payload

    def stream(self, request: AIRequest) -> Iterator[str]:
        for chunk in self.stream_chat(request):
            if chunk.content:
                yield chunk.content

    def stream_chat(self, request: AIRequest) -> Iterator[AIStreamChunk]:
        collected_calls: dict[int, dict[str, Any]] = {}
        try:
            with requests.post(
                f"{self.host}/api/chat",
                json=self._payload(request, stream=True),
                stream=True,
                timeout=self.timeout,
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines(decode_unicode=True):
                    if not line:
                        continue
                    try:
                        item = json.loads(line)
                    except (json.JSONDecodeError, TypeError) as error:
                        raise BackendResponseError(
                            "Invalid JSON in Ollama streaming response"
                        ) from error
                    if not isinstance(item, dict):
                        raise BackendResponseError(
                            "Ollama streaming item must be an object"
                        )
                    message = item.get("message", {})
                    if not isinstance(message, dict):
                        raise BackendResponseError(
                            "Invalid message in Ollama streaming response"
                        )
                    content = message.get("content", "")
                    if content:
                        yield AIStreamChunk(content=str(content))

                    raw_calls = message.get("tool_calls", [])
                    if raw_calls and not isinstance(raw_calls, list):
                        raise BackendResponseError(
                            "Invalid tool_calls in Ollama streaming response"
                        )
                    for call_index, raw_call in enumerate(raw_calls or []):
                        if not isinstance(raw_call, dict):
                            continue
                        index = raw_call.get("index", call_index)
                        if not isinstance(index, int):
                            index = call_index
                        function = raw_call.get("function", {})
                        if not isinstance(function, dict):
                            continue
                        entry = collected_calls.setdefault(
                            index,
                            {"id": "", "name": "", "arguments": {}, "argument_text": ""},
                        )
                        entry["id"] = str(raw_call.get("id", entry["id"]))
                        entry["name"] = str(function.get("name", entry["name"]))
                        arguments = function.get("arguments", {})
                        if isinstance(arguments, dict):
                            entry["arguments"].update(arguments)
                        elif isinstance(arguments, str):
                            entry["argument_text"] += arguments
                    if item.get("done", False):
                        debug_print(
                            "\n[DEBUG AI Backend Final]",
                            json.dumps(item, ensure_ascii=False, indent=2),
                        )
                        calls: list[AIToolCall] = []
                        for entry in collected_calls.values():
                            arguments = entry["arguments"]
                            if entry["argument_text"]:
                                try:
                                    decoded = json.loads(entry["argument_text"])
                                except json.JSONDecodeError as error:
                                    raise BackendResponseError(
                                        "Invalid tool arguments in Ollama stream"
                                    ) from error
                                if not isinstance(decoded, dict):
                                    raise BackendResponseError(
                                        "Tool arguments must be an object"
                                    )
                                arguments.update(decoded)
                            if not entry["name"] or not isinstance(arguments, dict):
                                raise BackendResponseError(
                                    "Invalid tool call in Ollama stream"
                                )
                            calls.append(
                                AIToolCall(
                                    name=entry["name"],
                                    arguments=arguments,
                                    call_id=entry["id"],
                                )
                            )
                        yield AIStreamChunk(tool_calls=tuple(calls), done=True)
                        break
        except requests.exceptions.ConnectionError as error:
            raise BackendConnectionError(str(error)) from error
        except requests.exceptions.Timeout as error:
            raise BackendTimeoutError(str(error)) from error
        except requests.exceptions.HTTPError as error:
            raise BackendRequestError(_http_error_detail(error)) from error
        except requests.exceptions.RequestException as error:
            raise BackendRequestError(_http_error_detail(error)) from error

    def complete(self, request: AIRequest) -> AIResponse:
        try:
            response = requests.post(
                f"{self.host}/api/chat",
                json=self._payload(request, stream=False),
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.ConnectionError as error:
            raise BackendConnectionError(str(error)) from error
        except requests.exceptions.Timeout as error:
            raise BackendTimeoutError(str(error)) from error
        except requests.exceptions.HTTPError as error:
            raise BackendRequestError(_http_error_detail(error)) from error
        except requests.exceptions.RequestException as error:
            raise BackendRequestError(_http_error_detail(error)) from error
        except (ValueError, TypeError) as error:
            raise BackendResponseError(str(error)) from error

        if not isinstance(data, dict):
            raise BackendResponseError("Ollama response must be an object")
        message = data.get("message", {})
        if not isinstance(message, dict):
            raise BackendResponseError("Invalid message in Ollama response")

        tool_calls: list[AIToolCall] = []
        raw_calls = message.get("tool_calls", [])
        if raw_calls is not None and not isinstance(raw_calls, list):
            raise BackendResponseError("Invalid tool_calls in Ollama response")
        for raw_call in raw_calls or []:
            function = raw_call.get("function", {}) if isinstance(raw_call, dict) else {}
            name = function.get("name") if isinstance(function, dict) else None
            arguments = function.get("arguments", {}) if isinstance(function, dict) else {}
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError as error:
                    raise BackendResponseError(
                        "Invalid tool arguments in Ollama response"
                    ) from error
            if not isinstance(name, str) or not name or not isinstance(arguments, dict):
                raise BackendResponseError("Invalid tool call in Ollama response")
            tool_calls.append(
                AIToolCall(
                    name=name,
                    arguments=arguments,
                    call_id=str(raw_call.get("id", "")),
                )
            )

        content = message.get("content", "")
        if not isinstance(content, str):
            raise BackendResponseError("Invalid content in Ollama response")
        return AIResponse(content=content, tool_calls=tuple(tool_calls), raw=data)


BackendFactory = Callable[[dict[str, Any]], AIBackend]
_BACKEND_FACTORIES: dict[str, BackendFactory] = {}


def register_backend(provider: str, factory: BackendFactory) -> None:
    """Register a provider adapter without coupling ORION to its package."""
    if not provider or provider in _BACKEND_FACTORIES:
        raise ValueError(f"AI provider is invalid or already registered: {provider}")
    _BACKEND_FACTORIES[provider] = factory


def _create_ollama(config: dict[str, Any]) -> AIBackend:
    host = config.get("host", "http://localhost:11434")
    if not isinstance(host, str) or not host.startswith(("http://", "https://")):
        raise ValueError("AI backend host must be an HTTP(S) URL")
    connect_timeout = config.get("connect_timeout_seconds", 10)
    read_timeout = config.get("read_timeout_seconds", 120)
    if not isinstance(connect_timeout, (int, float)) or connect_timeout <= 0:
        raise ValueError("connect_timeout_seconds must be positive")
    if not isinstance(read_timeout, (int, float)) or read_timeout <= 0:
        raise ValueError("read_timeout_seconds must be positive")
    return OllamaBackend(host, connect_timeout, read_timeout)


register_backend("ollama", _create_ollama)


def _create_openjarvis(config: dict[str, Any]) -> AIBackend:
    from core.openjarvis_backend import create_openjarvis_backend

    return create_openjarvis_backend(config)


register_backend("openjarvis", _create_openjarvis)


def create_backend(config: dict[str, Any]) -> AIBackend:
    """Create a configured provider without exposing it to application code."""
    provider = config.get("provider", "ollama")
    if not isinstance(provider, str) or not provider:
        raise ValueError("AI provider must be a non-empty string")
    factory = _BACKEND_FACTORIES.get(provider)
    if factory is None:
        raise ValueError(f"Unsupported ORION AI provider: {provider}")
    return factory(config)
