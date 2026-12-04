"""Load ORION-owned AI backend settings from the local configuration file."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


CONFIG_PATH = Path(
    os.environ.get(
        "ORION_AI_CONFIG",
        str(Path(__file__).resolve().parent.parent / "config" / "ai.json"),
    )
).expanduser()
DEFAULT_AI_CONFIG: dict[str, Any] = {
    "provider": "ollama",
    "agent_tools_enabled": False,
    "model": "gemma3:4b",
    "host": "http://localhost:11434",
    "connect_timeout_seconds": 10,
    "read_timeout_seconds": 120,
    "temperature": 0.7,
    "options": {"num_ctx": 8192, "num_predict": 2048},
}


def load_ai_config() -> dict[str, Any]:
    """Return validated settings, retaining existing defaults if absent."""
    if not CONFIG_PATH.exists():
        return dict(DEFAULT_AI_CONFIG)
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as file:
            stored = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Nu pot citi configurarea AI ORION: {error}") from error
    if not isinstance(stored, dict):
        raise ValueError("Configurarea AI ORION trebuie să fie un obiect JSON.")

    config = dict(DEFAULT_AI_CONFIG)
    config.update(stored)
    if not isinstance(config.get("agent_tools_enabled"), bool):
        raise ValueError("agent_tools_enabled must be true or false.")
    options = config.get("options")
    if not isinstance(options, dict):
        raise ValueError("Câmpul options din configurarea AI trebuie să fie un obiect.")
    if not isinstance(config.get("model"), str) or not config["model"].strip():
        raise ValueError("Numele modelului AI trebuie să fie un text nevid.")
    temperature = config.get("temperature")
    if not isinstance(temperature, (int, float)) or not 0 <= temperature <= 2:
        raise ValueError("temperature trebuie să fie un număr între 0 și 2.")
    return config
