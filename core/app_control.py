
import json
import subprocess
import shutil
import psutil
import ctypes
from ctypes import wintypes
import time
import os
import re
import unicodedata
from pathlib import Path

from core.debug import debug_print


# Directorul principal ORION
BASE_DIR = Path(__file__).resolve().parent.parent

# Registrul aplicațiilor
REGISTRY_PATH = BASE_DIR / "config" / "app_registry.json"

# Procese care nu trebuie țintite de App Control, chiar dacă sunt configurate.
PROTECTED_PROCESS_NAMES = {
    "applicationframehost.exe", "csrss.exe", "dwm.exe", "explorer.exe",
    "lsass.exe", "memory compression", "registry", "secure system",
    "services.exe", "smss.exe", "svchost.exe", "system",
    "system idle process", "wininit.exe", "winlogon.exe",
}


def normalize_app_name(value):
    """Normalizează diacriticele, majusculele și spațiile pentru potrivire."""
    if not isinstance(value, str):
        return ""
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    return " ".join(
        "".join(char for char in decomposed
                if not unicodedata.combining(char)).split()
    )


def _result(action, app, status, message, success=False):
    return {
        "success": success,
        "action": action,
        "app": app,
        "status": status,
        "message": message,
    }


def _find_app_processes(app):
    """Returnează PID-urile potrivite; accesul refuzat nu este fatal."""
    target = app["process"].casefold()
    pids = set()
    for process in psutil.process_iter(["name"]):
        try:
            name = process.info.get("name")
            if name and name.casefold() == target:
                pids.add(process.pid)
        except psutil.AccessDenied:
            debug_print("[APP_CONTROL] Process scan denied")
            raise
        except (psutil.NoSuchProcess, psutil.ZombieProcess):
            continue
    return pids


def _get_user32():
    if os.name != "nt":
        raise OSError("App Control este disponibil doar pe Windows")
    return ctypes.WinDLL("user32", use_last_error=True)


def _is_window_displayed(user32, hwnd):
    """Exclude ferestrele dispărute, ascunse sau mascate de DWM (UWP)."""
    user32.IsWindow.argtypes = [wintypes.HWND]
    user32.IsWindow.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    if not user32.IsWindow(hwnd) or not user32.IsWindowVisible(hwnd):
        return False

    dwm = ctypes.WinDLL("dwmapi", use_last_error=True)
    dwm.DwmGetWindowAttribute.argtypes = [
        wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD
    ]
    dwm.DwmGetWindowAttribute.restype = ctypes.c_long
    cloaked = wintypes.DWORD()
    result = dwm.DwmGetWindowAttribute(
        hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked)
    )  # DWMWA_CLOAKED
    if result < 0:
        # Fereastra poate dispărea între enumerare și interogarea DWM.
        if not user32.IsWindow(hwnd):
            return False
        raise OSError("Nu am putut verifica vizibilitatea ferestrei prin DWM")
    return cloaked.value == 0


def load_app_registry():
    """Încarcă și validează registrul aplicațiilor."""

    if not REGISTRY_PATH.is_file():
        debug_print("[APP_CONTROL] Registry not found")
        return {}

    try:
        with REGISTRY_PATH.open("r", encoding="utf-8") as file:
            registry = json.load(file)

        if not isinstance(registry, dict):
            debug_print("[APP_CONTROL] Invalid registry format")
            return {}

        aliases_seen = {}

        for app_name, config in registry.items():
            if not isinstance(config, dict):
                debug_print(f"[APP_CONTROL] Invalid app: {app_name}")
                return {}

            if (
                not isinstance(app_name, str)
                or not app_name.strip()
                or not isinstance(config.get("aliases"), list)
                or not all(
                    isinstance(alias, str) and alias.strip()
                    for alias in config["aliases"]
                )
                or not isinstance(config.get("executable"), str)
                or not config["executable"].strip()
                or not isinstance(config.get("process"), str)
                or not config["process"].strip()
                or Path(config["process"]).name != config["process"]
                or Path(config["process"]).name.casefold()
                   in PROTECTED_PROCESS_NAMES
                or not isinstance(config.get("protected"), bool)
                or not isinstance(config.get("allow_background_launch", False), bool)
                or ("window_title" in config
                    and not isinstance(config["window_title"], str))
            ):
                debug_print(
                    f"[APP_CONTROL] Invalid configuration: {app_name}"
                )
                return {}

            executable = config["executable"].strip()
            if (any(char in executable for char in '\0\r\n"<>|')
                    or re.search(r"[&^]", executable)):
                debug_print(f"[APP_CONTROL] Unsafe executable entry: {app_name}")
                return {}

            for label in [app_name, *config["aliases"]]:
                key = normalize_app_name(label)
                owner = aliases_seen.get(key)
                if owner is not None and owner != app_name:
                    debug_print("[APP_CONTROL] Ambiguous application aliases")
                    return {}
                aliases_seen[key] = app_name

        debug_print(
            f"[APP_CONTROL] Loaded {len(registry)} applications"
        )

        return registry

    except (OSError, json.JSONDecodeError) as error:
        debug_print(f"[APP_CONTROL] Registry error: {type(error).__name__}")
        return {}

def find_app(app_name):
    """Identifică o aplicație după nume sau alias."""

    registry = load_app_registry()

    # Normalizăm numele introdus de utilizator
    search_name = normalize_app_name(app_name)

    for name, config in registry.items():

        # Verificăm numele oficial
        if search_name == normalize_app_name(name):
            return {
                "name": name,
                **config
            }

        # Verificăm aliasurile
        for alias in config["aliases"]:
            if search_name == normalize_app_name(alias):
                return {
                    "name": name,
                    **config
                }

    debug_print("[APP_CONTROL] Application not found")

    return None

def open_app(app_name):
    """Deschide o aplicație configurată în registru."""

    app = find_app(app_name)

    if app is None:
        return _result("open", app_name, "error",
                       f"Aplicația '{app_name}' nu este configurată.")

    process_name = Path(app["process"]).name.casefold()
    if process_name in PROTECTED_PROCESS_NAMES:
        return _result("open", app["name"], "error",
                       "Aplicația folosește un proces de sistem protejat.")

    try:
        target_pids = _find_app_processes(app)
        windows = _find_app_windows(app, target_pids) if target_pids else []
        if windows:
            return _result("open", app["name"], "already_running",
                           f"{app['name']} este deja deschisă.", True)
        if target_pids and not app.get("allow_background_launch", False):
            return _result("open", app["name"], "pending",
                           f"{app['name']} rulează în fundal; nu am lansat o instanță duplicată.")
    except Exception as error:
        debug_print(f"[APP_CONTROL] Existing instance check failed: {type(error).__name__}")
        return _result("open", app["name"], "error",
                       f"Nu am putut verifica dacă {app['name']} este deja deschisă.")

    executable = app["executable"].strip()
    candidate = Path(executable)
    if candidate.is_absolute() or candidate.parent != Path("."):
        executable_path = str(candidate) if candidate.is_file() else None
    else:
        executable_path = shutil.which(executable)

    if (executable_path is None
            or Path(executable_path).suffix.casefold() not in {".exe", ".com"}):
        return _result("open", app["name"], "error",
                       f"Nu am găsit un executabil Windows valid pentru {app['name']}.")

    try:
        subprocess.Popen(
            [executable_path],
            shell=False
        )

        debug_print(
            f"[APP_CONTROL] Started: {app['name']}"
        )

        return _result("open", app["name"], "launched",
                       f"Am trimis cererea de lansare pentru {app['name']}.", True)

    except OSError as error:
        debug_print(f"[APP_CONTROL] Open failed: {type(error).__name__}")

        return _result("open", app["name"], "error",
                       f"Nu am putut lansa {app['name']}.")

def is_app_running(app_name):
    """Verifică dacă o aplicație rulează."""

    return check_app_running(app_name)["status"] == "running"


def check_app_running(app_name):
    """Returnează o stare distinctă când procesul nu poate fi verificat."""
    app = find_app(app_name)
    if app is None:
        return _result("check", app_name, "error",
                       f"Aplicația '{app_name}' nu este configurată.")

    try:
        running = bool(_find_app_processes(app))
    except psutil.AccessDenied:
        return _result("check", app["name"], "error",
                       f"Nu am permisiunea să verific starea {app['name']}.")

    if running:
        debug_print(f"[APP_CONTROL] Running: {app['name']}")
        return _result("check", app["name"], "running",
                       f"Da, {app['name']} rulează.", True)

    debug_print(
        f"[APP_CONTROL] Not running: {app['name']}"
    )

    return _result("check", app["name"], "not_running",
                   f"Nu, {app['name']} nu rulează.")

def _find_app_windows(app, target_pids):
    """Găsește ferestrele vizibile ale aplicației, inclusiv gazda UWP."""
    if not target_pids:
        return []

    user32 = _get_user32()
    CALLBACK = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [CALLBACK, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.DWORD)
    ]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int

    expected_title = normalize_app_name(app.get("window_title", ""))
    windows = []

    def enum_callback(hwnd, _lparam):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value not in target_pids or not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        title = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title, length + 1)
        if expected_title and expected_title not in normalize_app_name(title.value):
            return True
        windows.append(hwnd)
        return True

    callback = CALLBACK(enum_callback)
    user32.EnumWindows(callback, 0)
    # Verificăm DWM în afara callback-ului ctypes, pentru ca erorile să
    # ajungă la apelant și să nu fie înghițite de callback-ul Windows.
    windows = [hwnd for hwnd in windows if _is_window_displayed(user32, hwnd)]
    if windows:
        return windows

    uwp_windows = find_uwp_window(target_pids)
    if not expected_title:
        return uwp_windows

    matched = []
    for hwnd in uwp_windows:
        length = user32.GetWindowTextLengthW(hwnd)
        title = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title, length + 1)
        if expected_title in normalize_app_name(title.value):
            matched.append(hwnd)
    return matched


def find_uwp_window(target_pids):
    """Găsește fereastra UWP asociată proceselor indicate."""

    user32 = _get_user32()

    CALLBACK = ctypes.WINFUNCTYPE(
        wintypes.BOOL,
        wintypes.HWND,
        wintypes.LPARAM
    )

    user32.EnumWindows.argtypes = [CALLBACK, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL

    user32.EnumChildWindows.argtypes = [
        wintypes.HWND,
        CALLBACK,
        wintypes.LPARAM
    ]
    user32.EnumChildWindows.restype = wintypes.BOOL

    user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND,
        ctypes.POINTER(wintypes.DWORD)
    ]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD

    user32.GetClassNameW.argtypes = [
        wintypes.HWND,
        wintypes.LPWSTR,
        ctypes.c_int
    ]
    user32.GetClassNameW.restype = ctypes.c_int

    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL

    matches = []

    def get_class(hwnd):
        buffer = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, buffer, len(buffer))
        return buffer.value

    def enum_parent(hwnd, lparam):

        if get_class(hwnd) != "ApplicationFrameWindow":
            return True

        if not user32.IsWindowVisible(hwnd):
            return True

        found_child = False

        def enum_child(child_hwnd, child_lparam):
            nonlocal found_child

            pid = wintypes.DWORD()

            user32.GetWindowThreadProcessId(
                child_hwnd,
                ctypes.byref(pid)
            )

            if pid.value in target_pids:
                found_child = True
                return False

            return True

        child_callback = CALLBACK(enum_child)
        user32.EnumChildWindows(hwnd, child_callback, 0)

        if found_child:
            matches.append(hwnd)

        return True

    parent_callback = CALLBACK(enum_parent)
    user32.EnumWindows(parent_callback, 0)

    return [hwnd for hwnd in matches if _is_window_displayed(user32, hwnd)]

def _close_app_legacy(app_name):
    """Solicită închiderea normală a unei aplicații Windows."""

    return close_app(app_name)

    app = find_app(app_name)

    if app is None:
        return {
            "success": False,
            "action": "close",
            "app": app_name,
            "message": f"Aplicația '{app_name}' nu este configurată."
        }

    if app["protected"]:
        return {
            "success": False,
            "action": "close",
            "app": app["name"],
            "message": "Această aplicație este protejată."
        }

    target_name = app["process"].lower()

    # Identificăm procesele aplicației.
    target_pids = set()

    for process in psutil.process_iter(["name"]):
        try:
            name = process.info["name"]

            if name and name.lower() == target_name:
                target_pids.add(process.pid)

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if not target_pids:
        return {
            "success": False,
            "action": "close",
            "app": app["name"],
            "message": f"{app['name']} nu rulează."
        }

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    WM_CLOSE = 0x0010

    # Enumerăm ferestrele principale vizibile.
    windows = []

    CALLBACK = ctypes.WINFUNCTYPE(
        wintypes.BOOL,
        wintypes.HWND,
        wintypes.LPARAM
    )

    user32.EnumWindows.argtypes = [CALLBACK, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND,
        ctypes.POINTER(wintypes.DWORD)
    ]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL

    def enum_callback(hwnd, lparam):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(
            hwnd,
            ctypes.byref(pid)
        )

        if (
            pid.value in target_pids
            and user32.IsWindowVisible(hwnd)
        ):
            windows.append(hwnd)

        return True

    callback = CALLBACK(enum_callback)
    user32.EnumWindows(callback, 0)

    
    # Dacă nu găsim o fereastră clasică,
    # încercăm identificarea unei ferestre UWP.
    if not windows:
        debug_print(
            f"[APP_CONTROL] Checking UWP windows: {app['name']}"
        )

        windows = find_uwp_window(target_pids)

    if not windows:
        return {
            "success": False,
            "action": "close",
            "app": app["name"],
            "message": (
                f"Nu am găsit o fereastră asociată "
                f"aplicației {app['name']}."
            )
        }


    # Trimitem solicitarea de închidere fără a forța procesul.
    user32.PostMessageW.argtypes = [
        wintypes.HWND,
        wintypes.UINT,
        wintypes.WPARAM,
        wintypes.LPARAM
    ]
    user32.PostMessageW.restype = wintypes.BOOL

    sent = 0

    for hwnd in windows:
        if user32.PostMessageW(hwnd, WM_CLOSE, 0, 0):
            sent += 1

    if sent == 0:
        return {
            "success": False,
            "action": "close",
            "app": app["name"],
            "message": "Nu am putut solicita închiderea aplicației."
        }

    
    # Așteptăm maximum 3 secunde finalizarea închiderii.
    deadline = time.monotonic() + 3
    still_running = True

    while time.monotonic() < deadline:
        still_running = is_app_running(app["name"])

        if not still_running:
            break

        time.sleep(0.2)

    if not still_running:
        return {
            "success": True,
            "action": "close",
            "app": app["name"],
            "status": "closed",
            "message": f"{app['name']} a fost închis."
        }

    return {
        "success": False,
        "action": "close",
        "app": app["name"],
        "status": "pending",
        "message": (
            f"Am solicitat închiderea {app['name']}, "
            "dar aplicația încă rulează. "
            "Este posibil să aștepte salvarea sau să se închidă în fundal."
        )
    }


def close_app(app_name):
    """Solicită închiderea normală și verifică dispariția ferestrei vizate."""
    app = find_app(app_name)
    if app is None:
        return _result("close", app_name, "error",
                       f"Aplicația '{app_name}' nu este configurată.")
    if app["protected"]:
        return _result("close", app["name"], "error",
                       "Această aplicație este protejată.")
    if Path(app["process"]).name.casefold() in PROTECTED_PROCESS_NAMES:
        return _result("close", app["name"], "error",
                       "Închiderea procesului de sistem este interzisă.")

    try:
        target_pids = _find_app_processes(app)
        if not target_pids:
            return _result("close", app["name"], "not_running",
                           f"{app['name']} nu rulează.")
        windows = _find_app_windows(app, target_pids)
        if not windows:
            return _result("close", app["name"], "pending",
                           f"{app['name']} rulează în fundal, fără fereastră vizibilă.")

        user32 = _get_user32()
        user32.PostMessageW.argtypes = [
            wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
        ]
        user32.PostMessageW.restype = wintypes.BOOL
        user32.IsWindow.argtypes = [wintypes.HWND]
        user32.IsWindow.restype = wintypes.BOOL
        sent = [hwnd for hwnd in windows
                if user32.PostMessageW(hwnd, 0x0010, 0, 0)]
        if not sent:
            return _result("close", app["name"], "error",
                           f"Windows nu a acceptat solicitarea de închidere pentru {app['name']}.")

        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            if all(not _is_window_displayed(user32, hwnd) for hwnd in windows):
                return _result("close", app["name"], "closed",
                               f"Fereastra {app['name']} s-a închis.", True)
            time.sleep(0.2)

        return _result("close", app["name"], "pending",
                       f"Am solicitat închiderea {app['name']}, dar fereastra este încă deschisă. "
                       "Poate exista un dialog de salvare sau închiderea a fost anulată.")
    except Exception as error:
        debug_print(f"[APP_CONTROL] Close failed: {type(error).__name__}")
        return _result("close", app["name"], "error",
                       f"Nu am putut verifica sau solicita închiderea {app['name']}.")

