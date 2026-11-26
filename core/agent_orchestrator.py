"""ORION-owned, sequential multi-turn agent/tool loop."""

from __future__ import annotations

import json
from typing import Callable, Iterator

from core.ai import build_ai_request, get_ai_backend
from core.ai_backend import (
    AIBackendError,
    AIRequest,
    BackendConnectionError,
    BackendRequestError,
    BackendResponseError,
    BackendTimeoutError,
)
from core.default_tools import build_default_tool_registry
from core.permission_system import PermissionRequest
from core.tool_system import ToolExecutor


DEFAULT_MAX_TURNS = 5
MAX_TOOL_CALLS_PER_TURN = 5
MAX_TOTAL_TOOL_CALLS = 10


def run_agent(
    user_input: str,
    memory=None,
    profile=None,
    *,
    approval_callback: Callable[[PermissionRequest], bool] | None = None,
    max_turns: int = DEFAULT_MAX_TURNS,
) -> Iterator[str]:
    """Stream assistant text and execute only ORION-registered tools."""
    try:
        registry = build_default_tool_registry()
        executor = ToolExecutor(registry)
        base_request = build_ai_request(
            user_input,
            memory=memory,
            profile=profile,
            tools=registry.schemas(),
        )
        messages = list(base_request.messages)
        backend = get_ai_backend()

        turn_limit = min(max_turns, DEFAULT_MAX_TURNS)
        if turn_limit < 1:
            yield "Limita de ture trebuie să fie cel puțin unu."
            return
        total_tool_calls = 0

        for _turn in range(turn_limit):
            request = AIRequest(
                messages=messages,
                model=base_request.model,
                options=dict(base_request.options),
                tools=base_request.tools,
            )
            text_parts: list[str] = []
            tool_calls = []
            for chunk in backend.stream_chat(request):
                if chunk.content:
                    text_parts.append(chunk.content)
                    yield chunk.content
                if chunk.tool_calls:
                    tool_calls.extend(chunk.tool_calls)

            if not tool_calls:
                if not text_parts:
                    yield "Nu am primit un răspuns de la model. Încearcă din nou."
                return

            if len(tool_calls) > MAX_TOOL_CALLS_PER_TURN:
                yield "Modelul a solicitat prea multe unelte într-un singur pas; cererea a fost oprită."
                return
            if total_tool_calls + len(tool_calls) > MAX_TOTAL_TOOL_CALLS:
                yield "Am atins limita de apeluri de unelte pentru această solicitare."
                return

            assistant_content = "".join(text_parts)
            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_content,
                    "tool_calls": [
                        {
                            "type": "function",
                            "function": {
                                "name": call.name,
                                "arguments": call.arguments,
                            },
                        }
                        for call in tool_calls
                    ],
                }
            )

            # Calls are intentionally sequential. Each call is independently
            # authorized and validated before its existing executor is invoked.
            for call in tool_calls:
                total_tool_calls += 1
                result = executor.execute(
                    call.name,
                    call.arguments,
                    approval_callback=approval_callback,
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_name": call.name,
                        "content": result.content,
                    }
                )
                if result.denied:
                    yield "Acțiunea solicitată de ORION nu a fost aprobată sau nu este disponibilă."
                    return

        yield "Am atins limita de pași pentru această solicitare. Spune-mi ce vrei să continui."
    except BackendConnectionError as error:
        from core.debug import debug_print

        debug_print(f"\n[DEBUG ConnectionError] {error!r}")
        yield "\nNu mă pot conecta la motorul AI local. Verifică dacă este pornit."
    except BackendTimeoutError as error:
        from core.debug import debug_print

        debug_print(f"\n[DEBUG Timeout] {error!r}")
        yield "\nModelul AI a răspuns prea greu. Încearcă din nou."
    except BackendRequestError as error:
        from core.debug import debug_print

        debug_print(f"\n[DEBUG ProviderRequestError] {error!r}")
        yield f"\nMotorul AI a respins cererea. Verifică modelul și configurarea Ollama. Detalii: {error}"
    except BackendResponseError as error:
        from core.debug import debug_print

        debug_print(f"\n[DEBUG ParseError] {error!r}")
        yield "\nAm primit un răspuns neașteptat de la motorul AI."
    except AIBackendError as error:
        from core.debug import debug_print

        debug_print(f"\n[DEBUG BackendError] {error!r}")
        yield "\nEroare la comunicarea cu motorul AI."
    except (KeyError, ValueError, TypeError, json.JSONDecodeError) as error:
        from core.debug import debug_print

        debug_print(f"\n[DEBUG AgentError] {error!r}")
        yield "\nAm primit un răspuns neașteptat de la sistemul AI."
