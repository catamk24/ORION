"""Obsidian-backed conversation memory with a bounded in-process context window."""
from core.memory_interface import get_memory, load_conversation_memory
from core.debug import debug_print

_current_category = "conversations"


def load_memory():
    global _current_category
    messages = load_conversation_memory()
    latest_user = next((item for item in reversed(messages) if item.get("role") == "user"), None)
    if latest_user:
        _current_category = get_memory().categorize(latest_user.get("content", ""))
    return messages[-200:]


def add_message(memory, role, content):
    global _current_category
    if role == "user":
        _current_category = get_memory().categorize(content)
    item = {"role": role, "content": content}
    memory.append(item)
    memory = memory[-200:]
    try:
        get_memory().append_conversation(role, content, _current_category)
    except (OSError, ValueError) as error:
        debug_print(f"[MEMORY] Obsidian persistence failed: {type(error).__name__}: {error}")
    return memory
