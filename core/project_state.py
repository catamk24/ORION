import json
from pathlib import Path

PROJECT_STATE_FILE = (
    Path(__file__).resolve().parent.parent / "project_state.json"
)


def load_project_state():
    """Încarcă starea oficială a proiectului ORION."""
    if not PROJECT_STATE_FILE.exists():
        return {}

    try:
        with open(PROJECT_STATE_FILE, "r", encoding="utf-8") as file:
            state = json.load(file)

        if isinstance(state, dict):
            return state

        return {}

    except (json.JSONDecodeError, OSError):
        return {}