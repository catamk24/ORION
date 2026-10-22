"""File operations bounded to explicitly configured directories."""

import json
import hashlib
import os
import re
import secrets
import shutil
import stat
import time
import unicodedata
import ctypes
from ctypes import wintypes
from pathlib import Path

from core.debug import debug_print


BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "file_access.json"
MAX_TEXT_BYTES = 1_000_000
MAX_LIST_ITEMS = 200
MAX_SEARCH_RESULTS = 200
FILE_ATTRIBUTE_REPARSE_POINT = 0x400
DEFAULT_LIMITS = {
    "max_recursive_entries": 1000,
    "max_recursive_bytes": 50_000_000,
    "max_text_bytes": MAX_TEXT_BYTES,
    "confirmation_ttl_seconds": 120,
    "allow_permanent_delete": False,
}
_PENDING_AUTHORIZATIONS = {}
PROTECTED_PROJECT_PATHS = (
    BASE_DIR / ".git", BASE_DIR / ".venv", BASE_DIR / "core",
    BASE_DIR / "config", BASE_DIR / "tests", BASE_DIR / "Documentatie",
    BASE_DIR / "voice", BASE_DIR / "whisper", BASE_DIR / "models",
    BASE_DIR / "main.py", BASE_DIR / "AGENTS.md",
    BASE_DIR / "project_state.json", BASE_DIR / "memory.json",
    BASE_DIR / "profile.json",
)


class FileControlError(Exception):
    """Expected, user-facing File Control failure."""


def _is_reparse_point(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    attributes = getattr(info, "st_file_attributes", 0)
    return stat.S_ISLNK(info.st_mode) or bool(
        attributes & FILE_ATTRIBUTE_REPARSE_POINT
    )


def _reject_reparse_components(path):
    """Reject symlinks, junctions, and other reparse points in an existing path."""
    absolute = Path(os.path.abspath(path))
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current = current / part
        if not current.exists() and not current.is_symlink():
            continue
        if _is_reparse_point(current):
            raise FileControlError("Calea conține un link simbolic sau junction.")


def load_allowed_directories():
    """Return existing canonical roots; a missing/invalid config grants no access."""
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as file:
            config = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        debug_print(f"[FILE_CONTROL] Config unavailable: {type(error).__name__}")
        return []

    entries = config.get("allowed_directories") if isinstance(config, dict) else None
    if not isinstance(entries, list):
        debug_print("[FILE_CONTROL] Invalid allowed_directories config")
        return []

    roots = []
    for entry in entries:
        if not isinstance(entry, str) or not entry.strip():
            debug_print("[FILE_CONTROL] Invalid directory entry")
            return []
        candidate = Path(entry)
        if not candidate.is_absolute():
            debug_print("[FILE_CONTROL] Relative allowed directory rejected")
            return []
        try:
            _reject_reparse_components(candidate)
            root = candidate.resolve(strict=True)
            if not root.is_dir():
                return []
        except (OSError, RuntimeError, FileControlError) as error:
            debug_print(f"[FILE_CONTROL] Invalid allowed root: {type(error).__name__}")
            return []
        if root not in roots:
            roots.append(root)
    return roots


def _load_settings():
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as file:
            config = json.load(file)
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(config, dict):
        return {}
    settings = dict(DEFAULT_LIMITS)
    for key in ("max_recursive_entries", "max_recursive_bytes", "max_text_bytes",
                "confirmation_ttl_seconds"):
        value = config.get(key, settings[key])
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            return {}
        settings[key] = value
    allow_permanent = config.get("allow_permanent_delete", False)
    if not isinstance(allow_permanent, bool):
        return {}
    settings["allow_permanent_delete"] = allow_permanent
    return settings


def _within(path, root):
    try:
        common = os.path.commonpath((str(path), str(root)))
        return os.path.normcase(common) == os.path.normcase(str(root))
    except ValueError:
        return False


def _resolve_allowed_path(raw_path, roots=None):
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise FileControlError("Specifică o cale dintr-un director autorizat.")
    roots = load_allowed_directories() if roots is None else roots
    if not roots:
        raise FileControlError("Nu există directoare autorizate disponibile.")

    clean_path = raw_path.strip().strip('"')
    if ".." in Path(clean_path).parts:
        raise FileControlError("Căile care conțin '..' nu sunt permise.")
    requested = Path(clean_path)
    candidates = [requested] if requested.is_absolute() else [root / requested for root in roots]
    resolved_matches = []
    for candidate in candidates:
        try:
            _reject_reparse_components(candidate)
            resolved = candidate.resolve(strict=True)
            for root in roots:
                if _within(resolved, root):
                    _reject_reparse_components(resolved)
                    if resolved not in resolved_matches:
                        resolved_matches.append(resolved)
        except FileControlError:
            raise
        except (OSError, RuntimeError):
            continue
    if len(resolved_matches) == 1:
        return resolved_matches[0]
    if len(resolved_matches) > 1:
        raise FileControlError("Calea relativă este ambiguă între directoarele autorizate; specifică o cale completă.")
    raise FileControlError(
        "Calea nu există sau se află în afara directoarelor autorizate."
    )


def _result(action, status, message, **details):
    return {"action": action, "status": status, "message": message, **details}


def list_directory(path="."):
    try:
        target = _resolve_allowed_path(path)
        if not target.is_dir():
            raise FileControlError("Calea indicată nu este un director.")
        entries = []
        with os.scandir(target) as iterator:
            for entry in iterator:
                if len(entries) >= MAX_LIST_ITEMS:
                    break
                child = Path(entry.path)
                if _is_reparse_point(child):
                    entries.append({"name": entry.name, "type": "link_refuzat"})
                elif entry.is_dir(follow_symlinks=False):
                    entries.append({"name": entry.name, "type": "director"})
                elif entry.is_file(follow_symlinks=False):
                    entries.append({"name": entry.name, "type": "fișier"})
                else:
                    entries.append({"name": entry.name, "type": "nesuportat"})
        entries.sort(key=lambda item: item["name"].casefold())
        suffix = " (afișarea este limitată)" if len(entries) == MAX_LIST_ITEMS else ""
        return _result("list", "ok", f"Elemente găsite: {len(entries)}{suffix}.",
                       path=str(target), entries=entries)
    except FileControlError as error:
        return _result("list", "error", str(error))
    except OSError as error:
        debug_print(f"[FILE_CONTROL] List failed: {type(error).__name__}")
        return _result("list", "error", "Nu am putut lista directorul (acces refuzat sau eroare de sistem).")


def search_files(name_part, path="."):
    if not isinstance(name_part, str) or not name_part.strip():
        return _result("search", "error", "Specifică textul de căutare din numele fișierului.")
    try:
        root = _resolve_allowed_path(path)
        if not root.is_dir():
            raise FileControlError("Calea de căutare nu este un director.")
        needle = name_part.casefold()
        pending = [root]
        matches = []
        settings = _load_settings()
        scan_limit = settings.get("max_recursive_entries", DEFAULT_LIMITS["max_recursive_entries"])
        scanned = 0
        truncated = False
        while pending and len(matches) < MAX_SEARCH_RESULTS and not truncated:
            directory = pending.pop()
            _reject_reparse_components(directory)
            with os.scandir(directory) as iterator:
                for entry in iterator:
                    scanned += 1
                    if scanned > scan_limit:
                        truncated = True
                        break
                    child = Path(entry.path)
                    if _is_reparse_point(child):
                        continue
                    if needle in entry.name.casefold():
                        matches.append(str(child))
                        if len(matches) >= MAX_SEARCH_RESULTS:
                            break
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(child)
        matches.sort(key=str.casefold)
        suffix = " (căutarea a atins limita configurată)" if truncated else (
            " (afișarea este limitată)" if len(matches) == MAX_SEARCH_RESULTS else ""
        )
        return _result("search", "ok", f"Rezultate: {len(matches)}{suffix}.",
                       path=str(root), matches=matches)
    except FileControlError as error:
        return _result("search", "error", str(error))
    except OSError as error:
        debug_print(f"[FILE_CONTROL] Search failed: {type(error).__name__}")
        return _result("search", "error", "Căutarea nu a putut fi completată din cauza unei erori de acces sau sistem.")


def read_text_file(path):
    try:
        target = _resolve_allowed_path(path)
        if not target.is_file():
            raise FileControlError("Calea indicată nu este un fișier obișnuit.")
        limit = _load_settings().get("max_text_bytes", MAX_TEXT_BYTES)
        with target.open("rb") as file:
            raw_content = file.read(limit + 1)
        if len(raw_content) > limit:
            raise FileControlError(f"Fișierul depășește limita de citire de {limit} bytes.")
        content = raw_content.decode("utf-8-sig")
        return _result("read", "ok", f"Am citit fișierul {target.name}.",
                       path=str(target), content=content)
    except UnicodeError:
        return _result("read", "error", "Fișierul nu este text UTF-8 valid.")
    except FileControlError as error:
        return _result("read", "error", str(error))
    except OSError as error:
        debug_print(f"[FILE_CONTROL] Read failed: {type(error).__name__}")
        return _result("read", "error", "Nu am putut citi fișierul (acces refuzat sau eroare de sistem).")


def _normalize_command(value):
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def process_file_command(user_input):
    """Dispatch explicit Romanian read-only file commands."""
    normalized = _normalize_command(user_input.strip())
    match = re.fullmatch(
        r"(?:listeaza|afiseaza)\s+(?:fisierele|continutul(?:\s+directorului)?)\s+(?:din\s+)?(.+)",
        normalized,
    )
    if match:
        original = re.fullmatch(
            r"(?is)(?:listează|listeaza|afișează|afiseaza)\s+"
            r"(?:fișierele|fisierele|conținutul(?:\s+directorului)?|"
            r"continutul(?:\s+directorului)?)\s+(?:din\s+)?(.+)",
            user_input.strip(),
        )
        path = original.group(1) if original else match.group(1)
        result = list_directory(path)
        if result["status"] != "ok":
            return result["message"]
        lines = [result["message"]]
        lines.extend(f"- {entry['name']} ({entry['type']})" for entry in result["entries"])
        return "\n".join(lines)

    match = re.fullmatch(
        r"cauta\s+(?:fisierele|fisiere|folderele|foldere)\s+(?:cu\s+)?(.+?)\s+(?:in|din)\s+(.+)",
        normalized,
    )
    if match:
        original = re.fullmatch(
            r"(?is)(?:caută|cauta)\s+(?:fișierele|fisierele|fișiere|fisiere|folderele|foldere)"
            r"\s+(?:cu\s+)?(.+?)\s+(?:în|in|din)\s+(.+)",
            user_input.strip(),
        )
        term, path = original.groups() if original else match.groups()
        result = search_files(term.strip(), path.strip())
        if result["status"] != "ok":
            return result["message"]
        return result["message"] + ("\n" + "\n".join(f"- {item}" for item in result["matches"]) if result["matches"] else "")

    match = re.fullmatch(r"citeste\s+(?:fisierul\s+)?(.+)", normalized)
    if match:
        original = re.fullmatch(
            r"(?is)(?:citește|citeste)\s+(?:(?:fișierul|fisierul)\s+)?(.+)",
            user_input.strip(),
        )
        path = original.group(1) if original else match.group(1)
        result = read_text_file(path.strip())
        return result["content"] if result["status"] == "ok" else result["message"]

    # Confirmările sunt rutate local; un răspuns ambiguu nu ajunge la AI.
    if normalized.startswith(("confirma stergerea", "confirma inlocuirea")):
        return confirm_authorization(user_input)["message"]
    if _PENDING_AUTHORIZATIONS and normalized in {"da", "okay", "ok", "bine", "sigur", "nu", "anuleaza", "renunta", "refuz"}:
        if normalized in {"nu", "anuleaza", "renunta", "refuz"}:
            _PENDING_AUTHORIZATIONS.clear()
            return "Am anulat confirmările în așteptare; operația nu a fost executată."
        return "Un răspuns scurt precum «da» nu autorizează operația. Folosește expresia completă afișată sau anulează."

    raw = user_input.strip()
    match = re.fullmatch(
        r"(?is)(?:creează|creeaza|scrie)\s+fișierul\s+(.+?)"
        r"(?:\s+cu\s+textul\s+(.+))?",
        raw,
    ) or re.fullmatch(
        r"(?is)(?:creeaza|scrie)\s+fisierul\s+(.+?)"
        r"(?:\s+cu\s+textul\s+(.+))?",
        raw,
    )
    if match:
        path, content = match.groups()
        result = create_file(_unquote(path), _unquote(content or ""))
        return result["message"]

    match = re.fullmatch(
        r"(?is)(?:creează|creeaza)\s+(?:subfolderul|subdirectorul|folderul|directorul|dosarul)\s+(.+)",
        raw,
    )
    if match:
        return create_directory(_unquote(match.group(1)))["message"]

    match = re.fullmatch(
        r"(?is)(?:adaugă|adauga)\s+textul\s+(.+?)\s+la\s+(?:fișierul|fisierul)\s+(.+)",
        raw,
    )
    if match:
        text, path = match.groups()
        return append_text(_unquote(path), _unquote(text))["message"]

    match = re.fullmatch(
        r"(?is)(?:înlocuiește|inlocuieste)\s+conținutul\s+(?:din\s+)?"
        r"(?:fișierului|fisierului)\s+(.+?)\s+cu\s+(.+)",
        raw,
    ) or re.fullmatch(
        r"(?is)inlocuieste\s+continutul\s+(?:din\s+)?fisierului\s+(.+?)\s+cu\s+(.+)",
        raw,
    )
    if match:
        path, content = match.groups()
        return request_replace_text(_unquote(path), _unquote(content))["message"]

    pair_patterns = (
        ("copy", r"(?is)copiază\s+\"(.+?)\"\s+(?:în|in)\s+\"(.+?)\""),
        ("copy", r"(?is)copiaza\s+\"(.+?)\"\s+in\s+\"(.+?)\""),
        ("copy", r"(?is)copiază\s+(.+?)\s+în\s+(.+)"),
        ("copy", r"(?is)copiaza\s+(.+?)\s+in\s+(.+)"),
        ("move", r"(?is)mută\s+\"(.+?)\"\s+(?:în|in)\s+\"(.+?)\""),
        ("move", r"(?is)muta\s+\"(.+?)\"\s+in\s+\"(.+?)\""),
        ("move", r"(?is)mută\s+(.+?)\s+în\s+(.+)"),
        ("move", r"(?is)muta\s+(.+?)\s+in\s+(.+)"),
        ("rename", r"(?is)redenum(ește|este)\s+\"(.+?)\"\s+(?:în|in)\s+\"(.+?)\""),
        ("rename", r"(?is)redenum(ește|este)\s+(.+?)\s+(?:în|in)\s+(.+)"),
    )
    for action, pattern in pair_patterns:
        pair = re.fullmatch(pattern, raw)
        if pair:
            groups = pair.groups()
            if action == "rename" and len(groups) == 3:
                source, destination = groups[1], groups[2]
            else:
                source, destination = groups
            result = {"copy": copy_path, "move": move_path,
                      "rename": rename_path}[action](source, destination)
            return result["message"]

    match = re.fullmatch(
        r"(?is)(?:șterge|sterge)\s+(?:fișierul|fisierul|subfolderul|subdirectorul|folderul|directorul|dosarul)\s+(.+)",
        raw,
    )
    if match:
        return request_delete(_unquote(match.group(1)))["message"]

    match = re.fullmatch(
        r"(?is)(?:șterge|sterge)\s+definitiv\s+(?:fișierul|fisierul|subfolderul|subdirectorul|folderul|directorul|dosarul)\s+(.+)",
        raw,
    )
    if match:
        return request_delete(_unquote(match.group(1)), permanent=True)["message"]
    return None


def _unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'“”":
        if value[0] == "“" and value[-1] == "”":
            return value[1:-1]
        return value[1:-1]
    return value


def _resolve_mutation_path(raw_path, require_existing=False):
    """Resolve a source or destination under exactly one configured root."""
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise FileControlError("Specifică o cale validă.")
    clean_path = raw_path.strip().strip('"').strip("'")
    if ".." in Path(clean_path).parts:
        raise FileControlError("Căile care conțin '..' nu sunt permise.")
    roots = load_allowed_directories()
    if not roots:
        raise FileControlError("Nu există directoare autorizate disponibile.")
    requested = Path(clean_path)
    candidates = [requested] if requested.is_absolute() else [root / requested for root in roots]
    resolved_matches = []
    for candidate in candidates:
        try:
            _reject_reparse_components(candidate)
            resolved = candidate.resolve(strict=require_existing)
            if not any(_within(resolved, root) for root in roots):
                continue
            if resolved not in resolved_matches:
                resolved_matches.append(resolved)
        except FileControlError:
            raise
        except (OSError, RuntimeError):
            continue
    if len(resolved_matches) > 1:
        raise FileControlError("Calea relativă este ambiguă; specifică o cale completă.")
    if not resolved_matches:
        raise FileControlError("Calea nu există sau se află în afara directoarelor autorizate.")
    target = resolved_matches[0]
    if require_existing and not target.exists():
        raise FileControlError("Ținta nu există.")
    if _is_allowed_root(target):
        raise FileControlError("Nu este permisă modificarea sau ștergerea rădăcinii autorizate.")
    _ensure_not_protected(target)
    return target


def _is_allowed_root(path):
    return any(os.path.normcase(str(path)) == os.path.normcase(str(root))
               for root in load_allowed_directories())


def _ensure_not_protected(path):
    """Block operations on code paths and ancestors that contain project code."""
    candidate = Path(os.path.abspath(path))
    user_data_root = BASE_DIR / "date_utilizator"
    if _within(candidate, BASE_DIR) and not _within(candidate, user_data_root):
        raise FileControlError("Operațiile din repository sunt blocate în afara date_utilizator.")
    for protected in PROTECTED_PROJECT_PATHS:
        protected_path = Path(os.path.abspath(protected))
        if _within(candidate, protected_path) or _within(protected_path, candidate):
            raise FileControlError("Operațiile asupra codului și fișierelor interne ORION sunt blocate.")


def _tree_snapshot(target, include_content_hash=False):
    settings = _load_settings()
    max_entries = settings.get("max_recursive_entries", DEFAULT_LIMITS["max_recursive_entries"])
    max_bytes = settings.get("max_recursive_bytes", DEFAULT_LIMITS["max_recursive_bytes"])
    _reject_reparse_components(target)
    if not target.exists():
        raise FileControlError("Ținta nu mai există.")
    digest = hashlib.sha256()
    files = 0
    directories = 0
    total_bytes = 0
    items = [target]
    if target.is_dir():
        def raise_walk_error(error):
            raise error

        for current, dirnames, filenames in os.walk(
            target, topdown=True, onerror=raise_walk_error, followlinks=False
        ):
            current_path = Path(current)
            _reject_reparse_components(current_path)
            for name in list(dirnames):
                child = current_path / name
                if _is_reparse_point(child):
                    raise FileControlError("Operația recursivă conține un symlink sau junction; a fost blocată.")
                _ensure_not_protected(child)
                directories += 1
                items.append(child)
            for name in filenames:
                child = current_path / name
                if _is_reparse_point(child):
                    raise FileControlError("Operația recursivă conține un symlink sau junction; a fost blocată.")
                _ensure_not_protected(child)
                files += 1
                items.append(child)
            if len(items) > max_entries:
                raise FileControlError(f"Operația depășește limita de {max_entries} elemente recursive.")
    else:
        files = 1
        items = [target]
    if len(items) > max_entries:
        raise FileControlError(f"Operația depășește limita de {max_entries} elemente recursive.")
    for item in sorted(items, key=lambda entry: str(entry).casefold()):
        _reject_reparse_components(item)
        _ensure_not_protected(item)
        info = item.stat()
        relative = "." if item == target else str(item.relative_to(target))
        digest.update(f"{relative}|{info.st_mode}|{info.st_dev}|{info.st_ino}|{info.st_size}|{info.st_mtime_ns}".encode("utf-8"))
        if item.is_file():
            total_bytes += info.st_size
            if total_bytes > max_bytes:
                raise FileControlError(f"Operația depășește limita de {max_bytes} bytes.")
            if include_content_hash:
                with item.open("rb") as file:
                    while True:
                        block = file.read(65536)
                        if not block:
                            break
                        digest.update(block)
                after = item.stat()
                if (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns) != (
                    after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns
                ):
                    raise FileControlError("Fișierul s-a schimbat în timpul previzualizării.")
    return {
        "digest": digest.hexdigest(),
        "files": files,
        "directories": directories,
        "items": len(items),
        "bytes": total_bytes,
    }


def _validate_destination(raw_path):
    destination = _resolve_mutation_path(raw_path)
    parent = destination.parent
    if not parent.exists() or not parent.is_dir():
        raise FileControlError("Directorul destinație trebuie să existe.")
    _reject_reparse_components(parent)
    if destination.exists() or destination.is_symlink():
        raise FileControlError("Destinația există deja; nu se suprascrie automat.")
    return destination


def _operation_result(action, target, message, **details):
    return _result(action, "ok", message, path=str(target), **details)


def _atomic_write_existing(target, data, expected_digest):
    staging = target.with_name(f".orion-write-{secrets.token_hex(6)}.tmp")
    try:
        with staging.open("xb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        _reject_reparse_components(target.parent)
        if _tree_snapshot(target, include_content_hash=True)["digest"] != expected_digest:
            raise FileControlError("Fișierul s-a schimbat înainte de înlocuire; nu am scris conținutul.")
        os.replace(staging, target)
    finally:
        if staging.exists():
            staging.unlink()


def _rename_without_replacement(source, destination):
    """Move a same-volume item without asking Windows to replace a target."""
    if os.name == "nt":
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        move_file = kernel32.MoveFileW
        move_file.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
        move_file.restype = wintypes.BOOL
        if not move_file(str(source), str(destination)):
            raise ctypes.WinError(ctypes.get_last_error())
        return
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(str(destination))
    os.rename(source, destination)


def create_file(path, content=""):
    try:
        target = _validate_destination(path)
        if not isinstance(content, str):
            raise FileControlError("Conținutul trebuie să fie text.")
        limit = _load_settings().get("max_text_bytes", MAX_TEXT_BYTES)
        data = content.encode("utf-8")
        if len(data) > limit:
            raise FileControlError(f"Conținutul depășește limita de {limit} bytes.")
        _reject_reparse_components(target.parent)
        with target.open("xb") as file:
            file.write(data)
        return _operation_result("create_file", target, f"Am creat fișierul: {target}.")
    except FileControlError as error:
        return _result("create_file", "error", str(error))
    except OSError as error:
        debug_print(f"[FILE_CONTROL] Create file failed: {type(error).__name__}")
        return _result("create_file", "error", "Nu am putut crea fișierul.")


def create_directory(path, parents=True):
    try:
        target = _resolve_mutation_path(path)
        if target.exists():
            raise FileControlError("Directorul există deja; nu am modificat conținutul.")
        if not parents and not target.parent.is_dir():
            raise FileControlError("Directorul părinte nu există.")
        target.mkdir(parents=parents, exist_ok=False)
        return _operation_result("create_directory", target, f"Am creat directorul: {target}.")
    except FileControlError as error:
        return _result("create_directory", "error", str(error))
    except OSError as error:
        debug_print(f"[FILE_CONTROL] Create directory failed: {type(error).__name__}")
        return _result("create_directory", "error", "Nu am putut crea directorul.")


def append_text(path, text):
    try:
        target = _resolve_mutation_path(path, require_existing=True)
        if not target.is_file():
            raise FileControlError("Ținta nu este un fișier obișnuit.")
        if not isinstance(text, str):
            raise FileControlError("Textul trebuie să fie un șir de caractere.")
        limit = _load_settings().get("max_text_bytes", MAX_TEXT_BYTES)
        data = text.encode("utf-8")
        if target.stat().st_size > limit:
            raise FileControlError(f"Fișierul depășește deja limita de {limit} bytes.")
        snapshot = _tree_snapshot(target, include_content_hash=True)
        existing = target.read_bytes()
        if len(existing) + len(data) > limit:
            raise FileControlError(f"Fișierul ar depăși limita de {limit} bytes.")
        try:
            existing.decode("utf-8-sig")
        except UnicodeError:
            raise FileControlError("Fișierul existent nu este text UTF-8; nu am modificat conținutul.")
        _reject_reparse_components(target)
        _atomic_write_existing(target, existing + data, snapshot["digest"])
        return _operation_result("append", target, f"Am adăugat text în: {target}.")
    except FileControlError as error:
        return _result("append", "error", str(error))
    except OSError as error:
        debug_print(f"[FILE_CONTROL] Append failed: {type(error).__name__}")
        return _result("append", "error", "Nu am putut adăuga textul în fișier.")


def _confirmation_phrase(action, target, token):
    kind = "folderul" if target.is_dir() else "fișierul"
    if action == "delete":
        return f"CONFIRMĂ ȘTERGEREA {kind} {target} COD {token}"
    if action == "permanent_delete":
        return f"CONFIRMĂ ȘTERGEREA DEFINITIVĂ {kind} {target} COD {token}"
    return f"CONFIRMĂ ÎNLOCUIREA FIȘIERULUI {target} COD {token}"


def _request_authorization(action, target, summary, snapshot=None):
    settings = _load_settings()
    now = time.monotonic()
    for old_token, record in list(_PENDING_AUTHORIZATIONS.items()):
        if now - record["created"] > record["ttl"]:
            _PENDING_AUTHORIZATIONS.pop(old_token, None)
    token = secrets.token_hex(3).upper()
    phrase = _confirmation_phrase(action, target, token)
    try:
        snapshot = snapshot or _tree_snapshot(target, include_content_hash=True)
        verified_snapshot = _tree_snapshot(target, include_content_hash=True)
        if verified_snapshot["digest"] != snapshot["digest"]:
            return _result(action, "changed", "Ținta s-a schimbat în timpul previzualizării; cere o nouă operație.")
        snapshot = verified_snapshot
    except (FileControlError, OSError) as error:
        return _result(action, "error", str(error))
    ttl = settings.get("confirmation_ttl_seconds", 120)
    _PENDING_AUTHORIZATIONS[token] = {
        "action": action,
        "target": str(target),
        "phrase": phrase.casefold(),
        "snapshot": snapshot["digest"],
        "created": now,
        "ttl": ttl,
        "summary": summary,
    }
    return _result(
        action, "confirmation_required",
        f"Previzualizare: {summary}\nȚintă exactă: {target}\n"
        f"Pentru autorizare, trimite exact: {phrase}\n"
        f"Confirmarea expiră în {ttl} secunde și poate fi folosită o singură dată.",
        path=str(target), confirmation=phrase,
    )


def request_replace_text(path, content):
    try:
        target = _resolve_mutation_path(path, require_existing=True)
        if not target.is_file():
            raise FileControlError("Ținta nu este un fișier text obișnuit.")
        if not isinstance(content, str):
            raise FileControlError("Conținutul trebuie să fie text.")
        limit = _load_settings().get("max_text_bytes", MAX_TEXT_BYTES)
        if len(content.encode("utf-8")) > limit:
            raise FileControlError(f"Noul conținut depășește limita de {limit} bytes.")
        if target.stat().st_size > limit:
            raise FileControlError(f"Fișierul existent depășește limita de {limit} bytes.")
        try:
            target.read_text(encoding="utf-8-sig")
        except UnicodeError:
            raise FileControlError("Fișierul existent nu este text UTF-8; nu îl voi înlocui.")
        result = _request_authorization("replace_text", target,
                                        f"înlocuirea completă a conținutului ({target.stat().st_size} bytes)")
        if result["status"] == "confirmation_required":
            token = result["confirmation"].split(" COD ")[-1]
            _PENDING_AUTHORIZATIONS[token]["content"] = content
        return result
    except FileControlError as error:
        return _result("replace_text", "error", str(error))
    except OSError as error:
        debug_print(f"[FILE_CONTROL] Replace preview failed: {type(error).__name__}")
        return _result("replace_text", "error", "Nu am putut pregăti înlocuirea fișierului.")


def request_delete(path, permanent=False):
    try:
        settings = _load_settings()
        if permanent and not settings.get("allow_permanent_delete", False):
            raise FileControlError("Ștergerea definitivă este dezactivată în configurație.")
        target = _resolve_mutation_path(path, require_existing=True)
        action = "permanent_delete" if permanent else "delete"
        snapshot = _tree_snapshot(target, include_content_hash=True)
        if target.is_dir():
            detail = f"directorul și conținutul: {snapshot['files']} fișiere, {snapshot['directories']} subdirectoare"
        else:
            detail = "fișierul (1 fișier, 0 subdirectoare)"
        return _request_authorization(action, target, detail, snapshot=snapshot)
    except FileControlError as error:
        return _result("delete", "error", str(error))
    except OSError as error:
        debug_print(f"[FILE_CONTROL] Delete preview failed: {type(error).__name__}")
        return _result("delete", "error", "Nu am putut pregăti previzualizarea ștergerii.")


def _send_to_recycle_bin(target):
    if os.name != "nt":
        raise OSError("Recycle Bin este disponibil doar pe Windows")

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("wFunc", wintypes.UINT),
            ("pFrom", wintypes.LPCWSTR),
            ("pTo", wintypes.LPCWSTR),
            ("fFlags", wintypes.WORD),
            ("fAnyOperationsAborted", wintypes.BOOL),
            ("hNameMappings", ctypes.c_void_p),
            ("lpszProgressTitle", wintypes.LPCWSTR),
        ]

    operation = SHFILEOPSTRUCTW()
    operation.hwnd = None
    operation.wFunc = 3  # FO_DELETE
    operation.pFrom = str(target) + "\0\0"
    operation.pTo = None
    operation.fFlags = 0x0040 | 0x0010 | 0x0400  # ALLOWUNDO, NOCONFIRMATION, NOERRORUI
    operation.fAnyOperationsAborted = False
    operation.hNameMappings = None
    operation.lpszProgressTitle = None
    result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation))
    if result != 0 or operation.fAnyOperationsAborted:
        raise OSError(f"Windows Recycle Bin operation failed ({result})")


def confirm_authorization(phrase):
    normalized = str(phrase).strip().casefold()
    token = None
    authorization = None
    for candidate, record in _PENDING_AUTHORIZATIONS.items():
        if record["phrase"] == normalized:
            token, authorization = candidate, record
            break
    if authorization is None:
        return _result("confirm", "error", "Nu există o confirmare exactă, activă și asociată acestei operații.")
    # Valid confirmation is single-use, including if the target changed or execution fails.
    _PENDING_AUTHORIZATIONS.pop(token, None)
    if time.monotonic() - authorization["created"] > authorization["ttl"]:
        return _result("confirm", "expired", "Confirmarea a expirat; solicită o previzualizare nouă.")
    target = Path(authorization["target"])
    try:
        current = _tree_snapshot(target, include_content_hash=True)
        if current["digest"] != authorization["snapshot"]:
            return _result("confirm", "changed", "Ținta s-a schimbat după previzualizare; operația a fost anulată.")
        _ensure_not_protected(target)
        _reject_reparse_components(target)
        action = authorization["action"]
        if action == "replace_text":
            content = authorization["content"].encode("utf-8")
            _atomic_write_existing(target, content, authorization["snapshot"])
            return _operation_result(action, target, f"Am înlocuit conținutul fișierului: {target}.")
        if action == "delete":
            _send_to_recycle_bin(target)
            return _operation_result(action, target, f"Am mutat ținta în Coșul de reciclare: {target}.")
        if action == "permanent_delete":
            if not _load_settings().get("allow_permanent_delete", False):
                return _result(action, "error", "Ștergerea definitivă este dezactivată; nu s-a șters nimic.")
            if target.is_dir():
                shutil.rmtree(target)
            else:
                target.unlink()
            return _operation_result(action, target, f"Am șters definitiv: {target}.")
        return _result("confirm", "error", "Tipul operației autorizate nu este recunoscut.")
    except (FileControlError, OSError) as error:
        debug_print(f"[FILE_CONTROL] Authorized operation failed: {type(error).__name__}")
        return _result("confirm", "error", f"Operația nu a fost finalizată: {error}")


def _validate_tree(path):
    return _tree_snapshot(path, include_content_hash=True)


def copy_path(source, destination):
    staging = None
    cleanup_failed = False
    try:
        src = _resolve_mutation_path(source, require_existing=True)
        dest = _validate_destination(destination)
        if src == dest or (src.is_dir() and _within(dest, src)):
            raise FileControlError("Sursa și destinația nu pot fi aceeași locație sau imbricate.")
        snapshot = _validate_tree(src)
        _reject_reparse_components(src)
        staging = dest.with_name(f".orion-copy-{secrets.token_hex(6)}.tmp")
        if src.is_dir():
            shutil.copytree(src, staging, symlinks=True)
        else:
            shutil.copy2(src, staging, follow_symlinks=False)
        if _validate_tree(src)["digest"] != snapshot["digest"]:
            raise FileControlError("Sursa s-a schimbat în timpul copierii; rezultatul temporar a fost eliminat.")
        _validate_destination(str(dest))
        _rename_without_replacement(staging, dest)
        staging = None
        return _result("copy", "ok", f"Am copiat {src} în {dest} ({snapshot['items']} elemente).",
                       source=str(src), destination=str(dest))
    except (FileControlError, OSError, shutil.Error) as error:
        if staging is not None:
            try:
                if staging.is_dir() and not _is_reparse_point(staging):
                    shutil.rmtree(staging)
                elif staging.exists() or staging.is_symlink():
                    staging.unlink()
            except OSError:
                cleanup_failed = True
                debug_print("[FILE_CONTROL] Could not clean copy staging path")
        debug_print(f"[FILE_CONTROL] Copy failed: {type(error).__name__}")
        suffix = f" Datele temporare pot rămâne la {staging}." if cleanup_failed else ""
        return _result("copy", "partial" if cleanup_failed else "error",
                       f"Copierea nu a fost completată: {error}.{suffix}")


def move_path(source, destination):
    staging = None
    cleanup_failed = False
    try:
        src = _resolve_mutation_path(source, require_existing=True)
        dest = _validate_destination(destination)
        if src == dest or (src.is_dir() and _within(dest, src)):
            raise FileControlError("Sursa și destinația nu pot fi aceeași locație sau imbricate.")
        snapshot = _validate_tree(src)
        _reject_reparse_components(src)
        try:
            _rename_without_replacement(src, dest)
        except OSError as error:
            # Cross-volume moves use shutil's copy-then-remove behavior; the
            # destination was checked absent first and source remains on error.
            if os.name != "nt" or getattr(error, "winerror", None) != 17:
                raise
            staging = dest.with_name(f".orion-move-{secrets.token_hex(6)}.tmp")
            if src.is_dir():
                shutil.copytree(src, staging, symlinks=True)
            else:
                shutil.copy2(src, staging, follow_symlinks=False)
            if _validate_tree(src)["digest"] != snapshot["digest"]:
                raise FileControlError("Sursa s-a schimbat în timpul mutării; am păstrat sursa și copia temporară.")
            _validate_destination(str(dest))
            _rename_without_replacement(staging, dest)
            staging = None
            if src.is_dir():
                try:
                    shutil.rmtree(src)
                except OSError as delete_error:
                    return _result("move", "partial",
                                   f"Destinația {dest} a fost creată, dar sursa {src} nu a putut fi eliminată; ambele au fost păstrate: {delete_error}",
                                   source=str(src), destination=str(dest))
            else:
                try:
                    src.unlink()
                except OSError as delete_error:
                    return _result("move", "partial",
                                   f"Destinația {dest} a fost creată, dar sursa {src} nu a putut fi eliminată; ambele au fost păstrate: {delete_error}",
                                   source=str(src), destination=str(dest))
        return _result("move", "ok", f"Am mutat {src} în {dest} ({snapshot['items']} elemente).",
                       source=str(src), destination=str(dest))
    except (FileControlError, OSError, shutil.Error) as error:
        if staging is not None:
            try:
                if staging.is_dir() and not _is_reparse_point(staging):
                    shutil.rmtree(staging)
                elif staging.exists() or staging.is_symlink():
                    staging.unlink()
            except OSError:
                cleanup_failed = True
                debug_print("[FILE_CONTROL] Could not clean move staging path")
        debug_print(f"[FILE_CONTROL] Move failed: {type(error).__name__}")
        suffix = f" Datele temporare pot rămâne la {staging}." if cleanup_failed else ""
        return _result("move", "partial" if cleanup_failed else "error",
                       f"Mutarea nu a fost completată: {error}.{suffix}")


def rename_path(source, destination):
    result = move_path(source, destination)
    if result["status"] == "ok":
        result["action"] = "rename"
        result["message"] = f"Am redenumit {result['source']} în {result['destination']}."
    return result
