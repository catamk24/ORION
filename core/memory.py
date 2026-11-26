from core.memory_interface import (
    MEMORY_FILE,
    load_conversation_memory,
    save_conversation_memory,
)


def load_memory():
    """Încarcă istoricul conversației din fișier."""
    return load_conversation_memory()


def save_memory(memory):
    """Salvează istoricul conversației în fișier."""
    save_conversation_memory(memory)


def add_message(memory, role, content):
    """Adaugă un mesaj și salvează istoricul."""
    memory.append({
        "role": role,
        "content": content
    })

    # Keep the same existing retention window (200 messages).
    memory = memory[-200:]

    save_memory(memory)

    try:
        from core.memory_interface import get_long_term_memory

        get_long_term_memory().append_conversation(role, content)
    except (OSError, ValueError) as error:
        from core.debug import debug_print

        debug_print(f"[MEMORY] Obsidian transcript append failed: {type(error).__name__}")

    return memory
