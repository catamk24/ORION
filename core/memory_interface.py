"""Obsidian-backed conversation and long-term memory for ORION."""
from __future__ import annotations

import json
from itertools import groupby
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LEGACY_MEMORY_FILE = PROJECT_ROOT / "memory.json"  # Read only during one-time migration.
LEGACY_PROFILE_FILE = PROJECT_ROOT / "profile.json"
DEFAULT_VAULT = PROJECT_ROOT / "date_utilizator" / "ORION_Obsidian_Memory"
MEMORY_CONFIG = PROJECT_ROOT / "config" / "memory.json"
ALLOWED_USER_ROOT = (PROJECT_ROOT / "date_utilizator").resolve()
CATEGORIES = {
    "conversations": "Conversa\u021bii simple",
    "projects": "Proiecte",
    "personal": "Via\u021b\u0103 personal\u0103",
}


def _assert_safe_user_path(path: Path) -> Path:
    if ".." in path.parts:
        raise ValueError("Memory paths cannot contain parent traversal")
    resolved = path.resolve()
    try:
        relative = path.absolute().relative_to(ALLOWED_USER_ROOT)
    except ValueError as error:
        raise ValueError("Memory path escaped ORION's user data root") from error
    current = ALLOWED_USER_ROOT
    for part in relative.parts:
        current /= part
        try:
            metadata = current.lstat()
        except FileNotFoundError:
            continue
        if current.is_symlink() or getattr(metadata, "st_file_attributes", 0) & 0x400:
            raise ValueError("Memory paths cannot contain links or reparse points")
    return resolved


def configured_vault_path() -> Path:
    if not MEMORY_CONFIG.exists():
        return DEFAULT_VAULT
    with MEMORY_CONFIG.open("r", encoding="utf-8") as file:
        config = json.load(file)
    if not isinstance(config, dict):
        raise ValueError("Memory config must be a JSON object")
    raw = config.get("obsidian_vault_path", str(DEFAULT_VAULT))
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("obsidian_vault_path must be a non-empty path")
    path = _assert_safe_user_path(Path(raw))
    if path == ALLOWED_USER_ROOT:
        raise ValueError("Use a dedicated subfolder for the Obsidian vault")
    return path


class ObsidianMemory:
    """Human-readable Markdown archive; no Obsidian plugin/API is required."""

    def __init__(self, vault_path: Path | None = None) -> None:
        self.vault_path = _assert_safe_user_path((vault_path or configured_vault_path()).resolve())
        if self.vault_path == ALLOWED_USER_ROOT:
            raise ValueError("Use a dedicated subfolder for the Obsidian vault")

    @staticmethod
    def _slug(value: str) -> str:
        return re.sub(r"[^a-zA-Z0-9_-]+", "_", value.strip()).strip("_")[:48] or "nota"

    @staticmethod
    def categorize(text: str) -> str:
        normalized = "".join(c for c in unicodedata.normalize("NFD", text.casefold())
                           if unicodedata.category(c) != "Mn")
        if re.search(r"\b(proiect|orion|licenta|robot|robotica|visual components|curs|facultate|tema)\w*\b", normalized):
            return "projects"
        if re.search(r"\b(personal|familie|sanatate|orasul meu|hobby|relatie|viata mea|preferinta)\w*\b", normalized):
            return "personal"
        if re.search(r"\b(memoreaza|tine minte|aminteste-ti)\b", normalized):
            return "personal"
        return "conversations"

    def _ensure_home(self) -> None:
        _assert_safe_user_path(self.vault_path)
        self.vault_path.mkdir(parents=True, exist_ok=True)
        home = self.vault_path / "ORION-Memory-Home.md"
        _assert_safe_user_path(home)
        if not home.exists():
            links = "\n".join(f"- [[Conversations/{key}/index|{label}]]" for key, label in CATEGORIES.items())
            home.write_text(
                "# ORION Memory\n\nThis is the primary memory vault. Conversations are archived automatically and can be reviewed in Obsidian.\n\n"
                "## Categories\n" + links + "\n- [[Memories/index|Saved facts]]\n",
                encoding="utf-8",
            )
        memories = self.vault_path / "Memories"
        _assert_safe_user_path(memories)
        memories.mkdir(parents=True, exist_ok=True)
        memory_index = memories / "index.md"
        _assert_safe_user_path(memory_index)
        if not memory_index.exists():
            memory_index.write_text("# Explicitly saved facts\n", encoding="utf-8")
        for key, label in CATEGORIES.items():
            folder = self.vault_path / "Conversations" / key
            _assert_safe_user_path(folder)
            folder.mkdir(parents=True, exist_ok=True)
            index = folder / "index.md"
            _assert_safe_user_path(index)
            if not index.exists():
                index.write_text(f"# {label}\n\nNotele zilnice din această categorie apar aici.\n", encoding="utf-8")

    def remember(self, topic: str, content: str) -> Path:
        if not topic.strip() or not content.strip():
            raise ValueError("Topic and content are required")
        folder = self.vault_path / "Memories"
        _assert_safe_user_path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        now = datetime.now().astimezone()
        path = folder / f"{now:%Y%m%d_%H%M%S_%f}_{self._slug(topic)}.md"
        path.write_text(
            f"---\ntype: orion-fact\ncreated: {now.isoformat()}\ntopic: {json.dumps(topic, ensure_ascii=False)}\n---\n\n"
            f"# {topic}\n\n[[ORION-Memory-Home]] · [[Memories]]\n\n{content.strip()}\n",
            encoding="utf-8",
        )
        return path

    def append_conversation(self, role: str, content: str, category: str | None = None) -> Path:
        if role not in {"user", "assistant"} or not isinstance(content, str) or not content.strip():
            raise ValueError("Invalid conversation entry")
        category = category if category in CATEGORIES else self.categorize(content)
        now = datetime.now().astimezone()
        folder = self.vault_path / "Conversations" / category
        path = folder / f"{now:%Y-%m-%d}.md"
        _assert_safe_user_path(path)
        folder.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_text(
                f"---\ntype: orion-conversation-day\ndate: {now:%Y-%m-%d}\ncategory: {category}\n---\n\n"
                f"# {CATEGORIES[category]} - {now:%Y-%m-%d}\n\n[[ORION-Memory-Home]] | [[index]]\n",
                encoding="utf-8",
            )
            with (folder / "index.md").open("a", encoding="utf-8") as file:
                file.write(f"- [[{now:%Y-%m-%d}]]\n")
        label = "Utilizator" if role == "user" else "ORION"
        with path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(f"\n## {now:%H:%M:%S.%f} [{role}]\n\n**{label}:**\n\n{content.strip()}\n")
        return path

    @staticmethod
    def _messages_from_note(text: str, date: str) -> list[tuple[str, dict[str, Any]]]:
        headers = list(re.finditer(r"(?m)^## (\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?) \[(user|assistant)\]\s*$", text))
        messages = []
        for index, header in enumerate(headers):
            stop = headers[index + 1].start() if index + 1 < len(headers) else len(text)
            content = text[header.end():stop].strip()
            content = re.sub(r"^\*\*(?:Utilizator|ORION):\*\*\s*", "", content).strip()
            messages.append((f"{date}T{header.group(1)}", {"role": header.group(2), "content": content}))
        return messages

    def recent_messages(self, limit: int = 200) -> list[dict[str, Any]]:
        root = self.vault_path / "Conversations"
        if not root.exists():
            return []
        paths = sorted(
            (path for path in root.rglob("*.md") if path.stem != "index" and re.fullmatch(r"\d{4}-\d{2}-\d{2}", path.stem)),
            key=lambda path: (path.stem, path.parent.name),
            reverse=True,
        )
        entries = []
        for _, daily_notes in groupby(paths, key=lambda path: path.stem):
            for path in daily_notes:
                try:
                    if path.is_symlink() or not path.is_file():
                        continue
                    _assert_safe_user_path(path)
                    entries.extend(self._messages_from_note(path.read_text(encoding="utf-8"), path.stem))
                except (OSError, ValueError):
                    continue
            if len(entries) >= limit:
                break
        entries.sort(key=lambda item: item[0])
        return [message for _, message in entries[-limit:]]

    def load_profile(self) -> dict[str, Any]:
        path = self.vault_path / "Personal" / "Profile.md"
        _assert_safe_user_path(path)
        if not path.exists():
            return {}
        try:
            text = path.read_text(encoding="utf-8")
            match = re.search(r"```json\s*(.*?)\s*```", text, re.S)
            data = json.loads(match.group(1)) if match else {}
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def save_profile(self, profile: dict[str, Any]) -> None:
        folder = self.vault_path / "Personal"
        _assert_safe_user_path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "Profile.md"
        payload = json.dumps(profile, ensure_ascii=False, indent=2)
        _assert_safe_user_path(path)
        temp = path.with_name(f".{path.name}.{datetime.now().timestamp():.6f}.tmp")
        _assert_safe_user_path(temp)
        temp.write_text(f"# Profil utilizator ORION\n\n```json\n{payload}\n```\n", encoding="utf-8")
        temp.replace(path)

    def import_legacy_data_once(self) -> int:
        marker = self.vault_path / ".orion-legacy-imported"
        _assert_safe_user_path(marker)
        if marker.exists():
            return 0
        imported = 0
        if LEGACY_MEMORY_FILE.is_file() and not LEGACY_MEMORY_FILE.is_symlink():
            try:
                data = json.loads(LEGACY_MEMORY_FILE.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                data = []
            if isinstance(data, list):
                category = "conversations"
                for item in data:
                    if isinstance(item, dict) and item.get("role") in {"user", "assistant"} and isinstance(item.get("content"), str) and item["content"].strip():
                        if item["role"] == "user":
                            category = self.categorize(item["content"])
                        self.append_conversation(item["role"], item["content"], category)
                        imported += 1
        if LEGACY_PROFILE_FILE.is_file() and not LEGACY_PROFILE_FILE.is_symlink() and not (self.vault_path / "Personal" / "Profile.md").exists():
            try:
                profile = json.loads(LEGACY_PROFILE_FILE.read_text(encoding="utf-8"))
                if isinstance(profile, dict):
                    self.save_profile(profile)
            except (OSError, json.JSONDecodeError):
                pass
        self._ensure_home()
        marker.write_text(f"Legacy import completed: {imported} messages, {datetime.now().astimezone().isoformat()}.\n", encoding="utf-8")
        return imported

    def search(self, query: str, limit: int = 5) -> list[dict[str, str]]:
        if not query.strip() or limit < 1 or not self.vault_path.exists():
            return []
        tokens = {token.casefold() for token in re.findall(r"\w+", query) if len(token) > 1}
        matches = []
        for path in self.vault_path.rglob("*.md"):
            if path.is_symlink() or not path.is_file():
                continue
            try:
                _assert_safe_user_path(path)
                content = path.read_text(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                continue
            lowered = content.casefold()
            score = sum(lowered.count(token) for token in tokens)
            if score:
                positions = [lowered.find(token) for token in tokens if lowered.find(token) >= 0]
                point = min(positions) if positions else 0
                start = max(0, point - 300)
                matches.append((score, path, content[start:start + 1200].strip()))
        matches.sort(key=lambda match: match[0], reverse=True)
        return [{"path": str(path.relative_to(self.vault_path)), "score": str(score), "content": excerpt}
                for score, path, excerpt in matches[:limit]]


_memory: ObsidianMemory | None = None


def get_memory() -> ObsidianMemory:
    global _memory
    if _memory is None:
        _memory = ObsidianMemory()
        _memory.import_legacy_data_once()
    return _memory


def remember_explicit_fact(topic: str, content: str) -> Path:
    return get_memory().remember(topic, content)


def search_long_term_memory(query: str, limit: int = 5) -> list[dict[str, str]]:
    return get_memory().search(query, limit)


def load_conversation_memory() -> list[dict[str, Any]]:
    return get_memory().recent_messages()
