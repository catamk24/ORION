"""ORION-owned, fail-closed authorization for agent-initiated tool calls."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "permissions.json"


@dataclass(frozen=True)
class PermissionRequest:
    tool_name: str
    arguments: dict[str, Any]
    reason: str


class PermissionManager:
    """Permit declared read-only tools; require per-call approval otherwise."""

    def __init__(self, config_path: Path | None = None) -> None:
        self.config_path = config_path or CONFIG_PATH
        self.config = self._load_config()

    def _load_config(self) -> dict[str, Any]:
        defaults: dict[str, Any] = {
            "read_only_tools": [
                "calculator_calculate",
                "project_state_get",
                "weather_get",
                "web_search",
                "app_status",
                "file_list",
                "file_search",
                "file_read",
                "memory_search",
            ],
            "always_deny": ["shell.exec", "python.exec", "system.command"],
        }
        if not self.config_path.exists():
            return defaults
        try:
            with self.config_path.open("r", encoding="utf-8") as file:
                config = json.load(file)
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"Invalid ORION permissions config: {error}") from error
        if not isinstance(config, dict):
            raise ValueError("ORION permissions config must be a JSON object")
        merged = {**defaults, **config}
        for key in ("read_only_tools", "always_deny"):
            if not isinstance(merged[key], list) or not all(
                isinstance(item, str) for item in merged[key]
            ):
                raise ValueError(f"{key} must be a list of tool names")
        return merged

    def authorize(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        risk: str,
        approval_callback: Callable[[PermissionRequest], bool] | None = None,
    ) -> bool:
        if tool_name in self.config["always_deny"]:
            return False
        if risk == "read_only" and tool_name in self.config["read_only_tools"]:
            return True
        if approval_callback is None:
            return False
        request = PermissionRequest(
            tool_name=tool_name,
            arguments=arguments,
            reason="Acțiunea poate modifica starea locală sau poate contacta un serviciu extern.",
        )
        try:
            return approval_callback(request) is True
        except Exception:
            return False
