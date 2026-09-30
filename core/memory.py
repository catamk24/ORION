
import json
from pathlib import Path

MEMORY_FILE = Path(__file__).resolve().parent.parent / "memory.json"


def load_memory():
    """Încarcă istoricul conversației din fișier."""
    if not MEMORY_FILE.exists():
        return []

    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as file:
            memory = json.load(file)

        if isinstance(memory, list):
            return memory

        return []

    except (json.JSONDecodeError, OSError):
        return []


def save_memory(memory):
    """Salvează istoricul conversației în fișier."""
    with open(MEMORY_FILE, "w", encoding="utf-8") as file:
        json.dump(memory, file, ensure_ascii=False, indent=4)


def add_message(memory, role, content):
    """Adaugă un mesaj și salvează istoricul."""
    memory.append({
        "role": role,
        "content": content
    })

    # Păstrăm ultimele 40 de mesaje
    memory = memory[-40:]

    save_memory(memory)

    return memory