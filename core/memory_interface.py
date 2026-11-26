"""ORION memory ports and local JSON/Obsidian-backed implementations."""

from __future__ import annotations

import json
import re
import stat
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol


PROJECT_ROOT = Path(__file__).resolve().parent.parent
MEMORY_FILE = PROJECT_ROOT / "memory.json"
DEFAULT_VAULT = PROJECT_ROOT / "date_utilizator" / "ORION_Obsidian_Memory"
MEMORY_CONFIG = PROJECT_ROOT / "config" / "memory.json"
ALLOWED_USER_ROOT = (PROJECT_ROOT / "date_utilizator").resolve()


def _assert_safe_user_path(path: Path) -> Path:
    if ".." in path.parts:
        raise ValueError("Memory paths cannot contain parent traversal")
    resolved = path.resolve()
    try:
        resolved.relative_to(ALLOWED_USER_ROOT)
    except ValueError as error:
        raise ValueError("Memory path escaped ORION's user data root") from error
    current = ALLOWED_USER_ROOT
    try:
        relative = path.absolute().relative_to(ALLOWED_USER_ROOT)
    except ValueError:
        relative = resolved.relative_to(ALLOWED_USER_ROOT)
        current = ALLOWED_USER_ROOT
    for part in relative.parts:
        current = current / part
        try:
            metadata = current.lstat()
        except FileNotFoundError:
            continue
        attributes = getattr(metadata, "st_file_attributes", 0)
        if current.is_symlink() or attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
            raise ValueError("Memory paths cannot contain links or reparse points")
    return resolved


class ConversationMemoryBackend(Protocol):
    def load(self) -> list[dict[str, Any]]: ...
    def save(self, messages: list[dict[str, Any]]) -> None: ...


class LongTermMemoryBackend(Protocol):
    def remember(self, topic: str, content: str) -> Path: ...
    def search(self, query: str, limit: int = 5) -> list[dict[str, str]]: ...


class JsonConversationMemory:
    """Compatibility implementation for ORION's existing memory.json."""

    def __init__(self, path: Path = MEMORY_FILE) -> None:
        self.path = path

    def load(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            with self.path.open("r", encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def save(self, messages: list[dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(
            f"{self.path.name}.{datetime.now().strftime('%Y%m%d%H%M%S%f')}.tmp"
        )
        with temporary.open("x", encoding="utf-8") as file:
            json.dump(messages, file, ensure_ascii=False, indent=4)
        temporary.replace(self.path)


def configured_vault_path() -> Path:
    if not MEMORY_CONFIG.exists():
        return DEFAULT_VAULT
    with MEMORY_CONFIG.open("r", encoding="utf-8") as file:
        config = json.load(file)
    if not isinstance(config, dict):
        raise ValueError("Memory config must be a JSON object")
    raw_path = config.get("obsidian_vault_path", str(DEFAULT_VAULT))
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ValueError("obsidian_vault_path must be a non-empty path")
    path = _assert_safe_user_path(Path(raw_path))
    if path == ALLOWED_USER_ROOT:
        raise ValueError("Use a dedicated subfolder for the Obsidian vault")
    return path


class ObsidianMarkdownMemory:
    """Plain Markdown long-term memory; no Obsidian plugin/API is required."""

    def __init__(self, vault_path: Path | None = None) -> None:
        self.vault_path = (vault_path or configured_vault_path()).resolve()
        self.vault_path = _assert_safe_user_path(self.vault_path)
        if self.vault_path == ALLOWED_USER_ROOT:
            raise ValueError("Use a dedicated subfolder for the Obsidian vault")

    @staticmethod
    def _slug(value: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", value.strip()).strip("_")
        return (slug or "nota")[:48]

    def remember(self, topic: str, content: str) -> Path:
        if not topic.strip() or not content.strip():
            raise ValueError("Topic and content are required")
        _assert_safe_user_path(self.vault_path)
        self.vault_path.mkdir(parents=True, exist_ok=True)
        facts_dir = self.vault_path / "wiki"
        _assert_safe_user_path(facts_dir)
        facts_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S_%f")
        path = facts_dir / f"{timestamp}_{self._slug(topic)}.md"
        body = (
            f"---\ntype: orion-memory\ncreated: {datetime.now().astimezone().isoformat()}\n"
            f"topic: {json.dumps(topic, ensure_ascii=False)}\n---\n\n"
            f"# {topic}\n\n[[ORION-Memory-Home]]\n\n{content.strip()}\n"
        )
        with path.open("x", encoding="utf-8") as file:
            file.write(body)
        return path

    def append_conversation(self, role: str, content: str) -> Path:
        """Append each future exchange to a daily Obsidian transcript on D:."""
        if role not in {"user", "assistant"} or not isinstance(content, str):
            raise ValueError("Invalid conversation entry")
        _assert_safe_user_path(self.vault_path)
        conversations = self.vault_path / "raw"
        _assert_safe_user_path(conversations)
        conversations.mkdir(parents=True, exist_ok=True)
        now = datetime.now().astimezone()
        path = conversations / f"{now:%Y-%m-%d}.md"
        _assert_safe_user_path(path)
        label = "Utilizator" if role == "user" else "ORION"
        with path.open("a", encoding="utf-8", newline="\n") as file:
            if path.stat().st_size == 0:
                file.write("[[ORION-Memory-Home]]\n")
            file.write(f"\n## {now:%H:%M:%S} — {label}\n\n")
            file.write(content.strip() + "\n")
        return path

    def search(self, query: str, limit: int = 5) -> list[dict[str, str]]:
        if not query.strip() or limit < 1:
            return []
        if not self.vault_path.exists():
            return []
        tokens = {token.casefold() for token in re.findall(r"\w+", query) if len(token) > 1}
        matches: list[tuple[int, str, str]] = []
        memory_dirs = [
            self.vault_path / "wiki",
            self.vault_path / "raw",
            self.vault_path / "Memories",
            self.vault_path / "Conversations",
        ]
        scanned = 0
        for memory_dir in memory_dirs:
            if not memory_dir.exists():
                continue
            for path in sorted(memory_dir.rglob("*.md"), key=lambda item: item.name, reverse=True):
                scanned += 1
                if scanned > 500:
                    break
                if path.is_symlink() or not path.is_file():
                    continue
                try:
                    _assert_safe_user_path(path)
                    with path.open("rb") as file:
                        file.seek(max(0, path.stat().st_size - 100_000))
                        content = file.read().decode("utf-8", errors="replace")
                except (OSError, ValueError):
                    continue
                lowered = content.casefold()
                score = sum(lowered.count(token) for token in tokens)
                if score:
                    excerpt = content.strip().replace("\r", "")[:1200]
                    matches.append((score, str(path.relative_to(self.vault_path)), excerpt))
            if scanned > 500:
                break
        matches.sort(key=lambda item: item[0], reverse=True)
        return [
            {"path": path, "score": str(score), "content": excerpt}
            for score, path, excerpt in matches[:limit]
        ]


_conversation_backend = JsonConversationMemory()
_long_term_backend: ObsidianMarkdownMemory | None = None


def get_long_term_memory() -> ObsidianMarkdownMemory:
    global _long_term_backend
    if _long_term_backend is None:
        _long_term_backend = ObsidianMarkdownMemory()
    return _long_term_backend


def remember_explicit_fact(topic: str, content: str) -> Path:
    return get_long_term_memory().remember(topic, content)


def search_long_term_memory(query: str, limit: int = 5) -> list[dict[str, str]]:
    return get_long_term_memory().search(query, limit)


def load_conversation_memory() -> list[dict[str, Any]]:
    return _conversation_backend.load()


def save_conversation_memory(messages: list[dict[str, Any]]) -> None:
    _conversation_backend.save(messages)
