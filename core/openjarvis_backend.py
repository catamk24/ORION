"""OpenJarvis server adapter using ORION's provider-neutral chat contract."""

from __future__ import annotations

import json
import os
from typing import Any, Iterator

import requests

from core.ai_backend import (
    AIRequest, AIResponse, AIStreamChunk, AIToolCall,
    BackendConnectionError, BackendRequestError, BackendResponseError,
    BackendTimeoutError,
)


class OpenJarvisBackend:
    """Use OpenJarvis' local OpenAI-compatible API without importing its package."""

    def __init__(self, host="http://127.0.0.1:8000", api_key="", connect_timeout=5, read_timeout=120):
        self.host = host.rstrip("/")
        self.timeout = (connect_timeout, read_timeout)
        self.api_key = api_key

    @staticmethod
    def _messages(messages: Any) -> list[dict[str, Any]]:
        normalized = []
        pending_ids = []
        serial = 0
        for message in messages:
            item = dict(message)
            if item.get("role") == "assistant" and item.get("tool_calls"):
                calls = []
                for raw_call in item["tool_calls"]:
                    serial += 1
                    call = dict(raw_call)
                    call_id = str(call.get("id") or f"orion-call-{serial}")
                    function = dict(call.get("function") or {})
                    arguments = function.get("arguments", {})
                    if not isinstance(arguments, str):
                        arguments = json.dumps(arguments, ensure_ascii=False)
                    call.update(id=call_id, type="function")
                    call["function"] = {**function, "arguments": arguments}
                    calls.append(call)
                    pending_ids.append(call_id)
                item["tool_calls"] = calls
            elif item.get("role") == "tool":
                item["name"] = str(item.pop("tool_name", item.get("name", "tool")))
                item.setdefault("tool_call_id", pending_ids.pop(0) if pending_ids else "orion-call")
            normalized.append(item)
        return normalized

    def _payload(self, request: AIRequest, stream: bool) -> dict[str, Any]:
        options = dict(request.options)
        max_tokens = options.pop("max_tokens", options.pop("num_predict", None))
        options.pop("num_ctx", None)
        payload = {"model": request.model, "messages": self._messages(request.messages), "stream": stream, **options}
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if request.tools:
            payload["tools"] = list(request.tools)
        return payload

    def _headers(self):
        headers = {"Accept": "text/event-stream"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    @staticmethod
    def _parse_tool_calls(raw_calls: Any) -> tuple[AIToolCall, ...]:
        if raw_calls is None:
            return ()
        if not isinstance(raw_calls, list):
            raise BackendResponseError("Invalid OpenJarvis tool_calls response")
        calls = []
        for raw_call in raw_calls:
            function = raw_call.get("function", {}) if isinstance(raw_call, dict) else {}
            name = function.get("name") if isinstance(function, dict) else None
            arguments = function.get("arguments", {}) if isinstance(function, dict) else {}
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError as error:
                    raise BackendResponseError("Invalid OpenJarvis tool arguments") from error
            if not isinstance(name, str) or not name or not isinstance(arguments, dict):
                raise BackendResponseError("Invalid OpenJarvis tool call")
            calls.append(AIToolCall(name, arguments, str(raw_call.get("id", ""))))
        return tuple(calls)

    @staticmethod
    def _raise_request_error(error: requests.exceptions.RequestException) -> None:
        if isinstance(error, requests.exceptions.Timeout):
            raise BackendTimeoutError(str(error)) from error
        if isinstance(error, requests.exceptions.ConnectionError):
            raise BackendConnectionError(str(error)) from error
        raise BackendRequestError(str(error)) from error

    def complete(self, request: AIRequest) -> AIResponse:
        try:
            response = requests.post(f"{self.host}/v1/chat/completions", json=self._payload(request, False), headers=self._headers(), timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.RequestException as error:
            self._raise_request_error(error)
        except (ValueError, TypeError) as error:
            raise BackendResponseError(str(error)) from error
        try:
            message = data["choices"][0]["message"]
            content = message.get("content") or ""
            if not isinstance(content, str):
                raise TypeError("content must be a string")
            calls = self._parse_tool_calls(message.get("tool_calls"))
        except (KeyError, IndexError, TypeError) as error:
            raise BackendResponseError("Invalid OpenJarvis chat completion") from error
        return AIResponse(content=content, tool_calls=calls, raw=data)

    def stream(self, request: AIRequest) -> Iterator[str]:
        for chunk in self.stream_chat(request):
            if chunk.content:
                yield chunk.content

    def stream_chat(self, request: AIRequest) -> Iterator[AIStreamChunk]:
        collected: dict[int, dict[str, str]] = {}
        try:
            with requests.post(f"{self.host}/v1/chat/completions", json=self._payload(request, True), headers=self._headers(), stream=True, timeout=self.timeout) as response:
                response.raise_for_status()
                for raw_line in response.iter_lines(decode_unicode=True):
                    if not raw_line:
                        continue
                    line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line
                    if not line.startswith("data:"):
                        continue
                    data_text = line[5:].strip()
                    if data_text == "[DONE]":
                        break
                    try:
                        data = json.loads(data_text)
                        delta = data["choices"][0].get("delta", {})
                    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as error:
                        raise BackendResponseError("Invalid OpenJarvis stream event") from error
                    if delta.get("content"):
                        yield AIStreamChunk(content=str(delta["content"]))
                    for fallback_index, raw_call in enumerate(delta.get("tool_calls") or []):
                        index = raw_call.get("index", fallback_index)
                        entry = collected.setdefault(index, {"id": "", "name": "", "arguments": ""})
                        entry["id"] = entry["id"] or str(raw_call.get("id", ""))
                        function = raw_call.get("function", {})
                        entry["name"] += str(function.get("name", ""))
                        entry["arguments"] += str(function.get("arguments", ""))
        except requests.exceptions.RequestException as error:
            self._raise_request_error(error)
        calls = []
        for entry in collected.values():
            try:
                arguments = json.loads(entry["arguments"] or "{}")
            except json.JSONDecodeError as error:
                raise BackendResponseError("Invalid streamed OpenJarvis tool arguments") from error
            if not entry["name"] or not isinstance(arguments, dict):
                raise BackendResponseError("Invalid streamed OpenJarvis tool call")
            calls.append(AIToolCall(entry["name"], arguments, entry["id"]))
        yield AIStreamChunk(tool_calls=tuple(calls), done=True)


def create_openjarvis_backend(config: dict[str, Any]):
    host = config.get("host", "http://127.0.0.1:8000")
    if not isinstance(host, str) or not host.startswith(("http://", "https://")):
        raise ValueError("OpenJarvis host must be an HTTP(S) URL")
    connect_timeout = config.get("connect_timeout_seconds", 5)
    read_timeout = config.get("read_timeout_seconds", 120)
    if not isinstance(connect_timeout, (int, float)) or connect_timeout <= 0 or not isinstance(read_timeout, (int, float)) or read_timeout <= 0:
        raise ValueError("OpenJarvis timeouts must be positive")
    key_name = config.get("api_key_env", "OPENJARVIS_API_KEY")
    if not isinstance(key_name, str):
        raise ValueError("api_key_env must be a string")
    return OpenJarvisBackend(host, os.environ.get(key_name, ""), connect_timeout, read_timeout)


__all__ = ["OpenJarvisBackend", "create_openjarvis_backend"]
