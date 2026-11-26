"""Structured tool registry and guarded executor owned by ORION."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from core.permission_system import PermissionManager, PermissionRequest


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    risk: str = "read_only"


@dataclass(frozen=True)
class ToolResult:
    tool_name: str
    success: bool
    content: str
    denied: bool = False


@dataclass(frozen=True)
class Tool:
    spec: ToolSpec
    handler: Callable[..., Any]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.spec.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.spec.name}")
        self._tools[tool.spec.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def list_tools(self) -> tuple[Tool, ...]:
        return tuple(self._tools.values())

    def schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.spec.name,
                    "description": tool.spec.description,
                    "parameters": tool.spec.parameters,
                },
            }
            for tool in self._tools.values()
        ]


def _matches_type(value: Any, expected: str) -> bool:
    return {
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
    }.get(expected, lambda _v: False)(value)


class ToolExecutor:
    def __init__(
        self,
        registry: ToolRegistry,
        permissions: PermissionManager | None = None,
    ) -> None:
        self.registry = registry
        self.permissions = permissions or PermissionManager()

    @staticmethod
    def _validate_arguments(spec: ToolSpec, arguments: dict[str, Any]) -> None:
        schema = spec.parameters
        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be an object")
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        if any(key not in arguments for key in required):
            raise ValueError("Required tool arguments are missing")
        if schema.get("additionalProperties") is False:
            if any(key not in properties for key in arguments):
                raise ValueError("Unexpected tool argument")
        for key, value in arguments.items():
            prop = properties.get(key)
            if not isinstance(prop, dict) or not _matches_type(
                value, prop.get("type", "")
            ):
                raise ValueError(f"Invalid value for tool argument: {key}")

    def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        approval_callback: Callable[[PermissionRequest], bool] | None = None,
    ) -> ToolResult:
        tool = self.registry.get(name)
        if tool is None:
            return ToolResult(name, False, "Unealta nu este disponibilă.", denied=True)
        try:
            self._validate_arguments(tool.spec, arguments)
        except (TypeError, ValueError) as error:
            return ToolResult(name, False, f"Argumente invalide: {error}")

        if not self.permissions.authorize(
            name, arguments, tool.spec.risk, approval_callback
        ):
            return ToolResult(name, False, "Acțiunea nu a fost aprobată.", denied=True)
        try:
            result = tool.handler(**arguments)
        except Exception as error:
            return ToolResult(
                name,
                False,
                f"Unealta a eșuat ({type(error).__name__}).",
            )
        success = True
        if isinstance(result, str):
            content = result
        else:
            import json

            content = json.dumps(result, ensure_ascii=False, default=str)
            if isinstance(result, dict) and result.get("success") is False:
                success = False
        if len(content) > 12000:
            content = content[:12000] + "\n[Rezultatul a fost scurtat pentru context.]"
        return ToolResult(name, success, content)
