import json
import ctypes
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core import app_control
from core import commands


APP = {
    "name": "notepad",
    "aliases": ["notepad", "notes", "blocnotes"],
    "executable": "notepad.exe",
    "process": "notepad.exe",
    "protected": False,
}


class RegistryTests(unittest.TestCase):
    def load_registry(self, registry):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / "app_registry.json"
        path.write_text(json.dumps(registry), encoding="utf-8")
        return patch.object(app_control, "REGISTRY_PATH", path)

    def test_alias_normalization_ignores_diacritics_and_case(self):
        registry = {"notepad": {**APP, "aliases": ["blocnotes"]}}
        with self.load_registry(registry):
            self.assertEqual(app_control.find_app("  BLOCNOTÉS ")["name"], "notepad")

    def test_registry_rejects_system_processes(self):
        registry = {"bad": {**APP, "process": "csrss.exe"}}
        with self.load_registry(registry):
            self.assertEqual(app_control.load_app_registry(), {})

    def test_inaccessible_process_scan_is_reported(self):
        process = Mock()
        process.info = Mock()
        process.info.get.side_effect = app_control.psutil.AccessDenied(pid=10)
        with patch.object(app_control.psutil, "process_iter", return_value=[process]):
            with self.assertRaises(app_control.psutil.AccessDenied):
                app_control._find_app_processes(APP)

    def test_running_check_reports_access_denied_as_error(self):
        with patch.object(app_control, "find_app", return_value=APP), \
             patch.object(app_control, "_find_app_processes",
                          side_effect=app_control.psutil.AccessDenied(pid=10)):
            result = app_control.check_app_running("notepad")
        self.assertEqual(result["status"], "error")

    def test_registry_rejects_ambiguous_aliases(self):
        second = {**APP, "aliases": ["blocnotes"]}
        with self.load_registry({"notepad": APP, "editor": second}):
            self.assertEqual(app_control.load_app_registry(), {})

    def test_registry_rejects_shell_metacharacters_in_executable(self):
        bad = {**APP, "executable": "notepad.exe & calc.exe"}
        with self.load_registry({"notepad": bad}):
            self.assertEqual(app_control.load_app_registry(), {})

    def test_project_registry_contains_notepad_and_calculator(self):
        registry = app_control.load_app_registry()
        self.assertIn("notepad", registry)
        self.assertIn("calculator", registry)

    def test_background_launch_option_must_be_boolean(self):
        with self.load_registry({"notepad": {**APP, "allow_background_launch": "false"}}):
            self.assertEqual(app_control.load_app_registry(), {})


class OpenAppTests(unittest.TestCase):
    def setUp(self):
        self.find_app = patch.object(app_control, "find_app", return_value=APP)
        self.find_app.start()
        self.addCleanup(self.find_app.stop)

    def test_existing_window_prevents_duplicate_launch(self):
        with patch.object(app_control, "_find_app_processes", return_value={10}), \
             patch.object(app_control, "_find_app_windows", return_value=[100]), \
             patch.object(app_control.subprocess, "Popen") as launch:
            result = app_control.open_app("notepad")
        self.assertEqual(result["status"], "already_running")
        launch.assert_not_called()

    def test_background_process_prevents_duplicate_launch(self):
        with patch.object(app_control, "_find_app_processes", return_value={10}), \
             patch.object(app_control, "_find_app_windows", return_value=[]), \
             patch.object(app_control.subprocess, "Popen") as launch:
            result = app_control.open_app("notepad")
        self.assertEqual(result["status"], "pending")
        launch.assert_not_called()

    def test_calculator_background_launch_uses_configured_launcher(self):
        calculator = app_control.load_app_registry()["calculator"]
        calculator = {**calculator, "name": "calculator"}
        with patch.object(app_control, "find_app", return_value=calculator), \
             patch.object(app_control, "_find_app_processes", return_value={10}), \
             patch.object(app_control, "_find_app_windows", return_value=[]), \
             patch.object(app_control.shutil, "which", return_value=r"C:\Windows\System32\calc.exe"), \
             patch.object(app_control.subprocess, "Popen") as launch:
            result = app_control.open_app("calculator")
        self.assertEqual(result["status"], "launched")
        launch.assert_called_once_with([r"C:\Windows\System32\calc.exe"], shell=False)

    def test_background_launch_option_never_duplicates_visible_window(self):
        with patch.object(app_control, "find_app", return_value={**APP, "allow_background_launch": True}), \
             patch.object(app_control, "_find_app_processes", return_value={10}), \
             patch.object(app_control, "_find_app_windows", return_value=[100]), \
             patch.object(app_control.subprocess, "Popen") as launch:
            self.assertEqual(app_control.open_app("notepad")["status"], "already_running")
        launch.assert_not_called()

    def test_launch_uses_shell_false_and_reports_request(self):
        with patch.object(app_control, "_find_app_processes", return_value=set()), \
             patch.object(app_control.shutil, "which", return_value=r"C:\Windows\notepad.exe"), \
             patch.object(app_control.subprocess, "Popen") as launch:
            result = app_control.open_app("notepad")
        self.assertEqual(result["status"], "launched")
        self.assertTrue(result["success"])
        launch.assert_called_once_with([r"C:\Windows\notepad.exe"], shell=False)

    def test_missing_executable_is_rejected(self):
        with patch.object(app_control, "_find_app_processes", return_value=set()), \
             patch.object(app_control.shutil, "which", return_value=None), \
             patch.object(app_control.subprocess, "Popen") as launch:
            result = app_control.open_app("notepad")
        self.assertEqual(result["status"], "error")
        launch.assert_not_called()

    def test_unknown_application_is_not_executed(self):
        with patch.object(app_control, "find_app", return_value=None), \
             patch.object(app_control.subprocess, "Popen") as launch:
            result = app_control.open_app(r"C:\temp\unknown.exe")
        self.assertEqual(result["status"], "error")
        launch.assert_not_called()


class CloseAppTests(unittest.TestCase):
    def setUp(self):
        self.find_app = patch.object(app_control, "find_app", return_value=APP)
        self.find_app.start()
        self.addCleanup(self.find_app.stop)

    def test_not_running_has_explicit_status(self):
        with patch.object(app_control, "_find_app_processes", return_value=set()):
            result = app_control.close_app("notepad")
        self.assertEqual(result["status"], "not_running")

    def test_background_process_is_pending(self):
        with patch.object(app_control, "_find_app_processes", return_value={10}), \
             patch.object(app_control, "_find_app_windows", return_value=[]):
            result = app_control.close_app("notepad")
        self.assertEqual(result["status"], "pending")

    def test_protected_app_is_not_closed(self):
        protected = {**APP, "protected": True}
        with patch.object(app_control, "find_app", return_value=protected), \
             patch.object(app_control, "_find_app_processes") as processes:
            result = app_control.close_app("notepad")
        self.assertEqual(result["status"], "error")
        processes.assert_not_called()

    def test_closed_means_window_handle_disappeared(self):
        user32 = Mock()
        user32.PostMessageW.return_value = 1
        user32.IsWindow.return_value = 0
        with patch.object(app_control, "_find_app_processes", return_value={10}), \
             patch.object(app_control, "_find_app_windows", return_value=[100]), \
             patch.object(app_control, "_get_user32", return_value=user32):
            result = app_control.close_app("notepad")
        self.assertEqual(result["status"], "closed")
        user32.PostMessageW.assert_called_once_with(100, 0x0010, 0, 0)

    def test_cancelled_close_remains_pending(self):
        user32 = Mock()
        user32.PostMessageW.return_value = 1
        user32.IsWindow.return_value = 1
        with patch.object(app_control, "_find_app_processes", return_value={10}), \
             patch.object(app_control, "_find_app_windows", return_value=[100]), \
             patch.object(app_control, "_get_user32", return_value=user32), \
             patch.object(app_control.time, "monotonic", side_effect=[0, 4]), \
             patch.object(app_control.time, "sleep"):
            result = app_control.close_app("notepad")
        self.assertEqual(result["status"], "pending")


class WindowDetectionTests(unittest.TestCase):
    """Exercită enumerarea reală din modul cu API-uri Windows simulate."""

    def setUp(self):
        self.user32 = Mock()
        self.dwm = Mock()
        self.cloaked = 0
        self.uwp = False
        self.dwm_error = 0
        self.user32.IsWindow.return_value = True
        self.user32.IsWindowVisible.return_value = True
        self.user32.GetWindowTextLengthW.return_value = 10
        self.user32.GetWindowTextW.side_effect = lambda h, buf, size: setattr(buf, "value", "Calculator") or 10
        self.user32.GetClassNameW.side_effect = lambda h, buf, size: setattr(buf, "value", "ApplicationFrameWindow" if self.uwp else "NormalWindow") or 10
        self.user32.EnumWindows.side_effect = lambda callback, data: callback(100, data) or 1
        self.user32.EnumChildWindows.side_effect = lambda h, callback, data: callback(101, data) or 1

        def process_id(hwnd, pointer):
            pid = 20 if self.uwp and hwnd == 100 else 10
            ctypes.cast(pointer, ctypes.POINTER(app_control.wintypes.DWORD))[0] = pid
            return 1

        def get_attribute(hwnd, attribute, pointer, size):
            self.assertEqual(attribute, 14)
            ctypes.cast(pointer, ctypes.POINTER(app_control.wintypes.DWORD))[0] = self.cloaked
            return self.dwm_error

        self.user32.GetWindowThreadProcessId.side_effect = process_id
        self.dwm.DwmGetWindowAttribute.side_effect = get_attribute
        for replacement in (
            patch.object(app_control, "_get_user32", return_value=self.user32),
            patch.object(app_control.ctypes, "WinDLL", return_value=self.dwm),
        ):
            replacement.start()
            self.addCleanup(replacement.stop)

    def test_cloaked_classic_and_uwp_windows_are_excluded(self):
        for uwp in (False, True):
            for cloak in (1, 2, 4):
                with self.subTest(uwp=uwp, cloak=cloak):
                    self.uwp, self.cloaked = uwp, cloak
                    self.assertEqual(app_control._find_app_windows(APP, {10}), [])

    def test_displayed_classic_and_uwp_windows_are_found(self):
        for uwp in (False, True):
            with self.subTest(uwp=uwp):
                self.uwp = uwp
                self.assertEqual(app_control._find_app_windows(APP, {10}), [100])

    def test_unrelated_process_window_is_not_selected(self):
        self.assertEqual(app_control._find_app_windows(APP, {99}), [])

    def test_minimized_window_still_counts_as_open(self):
        self.user32.IsIconic.return_value = True
        self.assertEqual(app_control._find_app_windows(APP, {10}), [100])

    def test_dwm_failure_is_not_mistaken_for_absent_window(self):
        self.dwm_error = -1
        with self.assertRaises(OSError):
            app_control._find_app_windows(APP, {10})

    def test_close_can_finish_when_uwp_window_becomes_cloaked(self):
        self.uwp = True

        def close_window(*args):
            self.cloaked = 2
            return True

        self.user32.PostMessageW.side_effect = close_window
        with patch.object(app_control, "find_app", return_value=APP), \
             patch.object(app_control, "_find_app_processes", return_value={10}):
            result = app_control.close_app("notepad")
        self.assertEqual(result["status"], "closed")
        self.assertTrue(self.user32.IsWindow(100))
        self.user32.PostMessageW.assert_called_once_with(100, 0x0010, 0, 0)

    def test_visible_window_after_close_stays_pending(self):
        self.user32.PostMessageW.return_value = True
        with patch.object(app_control, "find_app", return_value=APP), \
             patch.object(app_control, "_find_app_processes", return_value={10}), \
             patch.object(app_control.time, "monotonic", side_effect=[0, 0, 4]), \
             patch.object(app_control.time, "sleep"):
            result = app_control.close_app("notepad")
        self.assertEqual(result["status"], "pending")


class CommandTests(unittest.TestCase):
    def test_capability_questions_get_local_answer_without_actions(self):
        questions = (
            "Poți să deschizi și să închizi aplicații pe calculatorul meu?",
            "Poti sa deschizi si sa inchizi aplicatii pe calculatorul meu",
            "Poți să deschizi aplicații?",
            "Poți să închizi programe Windows?",
            "Poți să deschizi, verifici și să închizi aplicații Windows?",
        )
        with patch.object(commands, "open_app") as opened, \
             patch.object(commands, "close_app") as closed, \
             patch.object(commands, "check_app_running") as checked, \
             patch.object(commands, "load_project_state", return_value={}), \
             patch.object(commands, "ask_ai") as ai:
            for question in questions:
                with self.subTest(question=question):
                    # main.py afișează acest răspuns direct, fără fallback la AI.
                    response = commands.process_command(question)
                    self.assertIsInstance(response, str)
                    self.assertIn("registrul local", response)
                    self.assertIn("nu am executat nicio acțiune", response)
                    self.assertNotIn("nu este configurată", response)
            opened.assert_not_called()
            closed.assert_not_called()
            checked.assert_not_called()
            ai.assert_not_called()

    def test_polite_specific_open_and_close_stay_local(self):
        with patch.object(commands, "open_app", return_value={"message": "cerere deschidere"}) as opened, \
             patch.object(commands, "close_app", return_value={"message": "cerere inchidere"}) as closed:
            self.assertEqual(commands.process_command("Poți să deschizi calculatorul?"), "cerere deschidere")
            self.assertEqual(commands.process_command("Poți să închizi notepad?"), "cerere inchidere")
        opened.assert_called_once_with("calculatorul")
        closed.assert_called_once_with("notepad")

    def test_unknown_specific_application_is_still_refused_locally(self):
        with patch.object(app_control.subprocess, "Popen") as launch, \
             patch.object(commands, "ask_ai") as ai:
            for request in (
                "deschide aplicatie_inexistenta_test",
                "Poți să deschizi aplicatie_inexistenta_test?",
                "Poți să deschizi C:\\temp\\file.txt?",
            ):
                with self.subTest(request=request):
                    self.assertIn("nu este configurată", commands.process_command(request))
            launch.assert_not_called()
            ai.assert_not_called()

    def test_romania_phrases_and_aliases_reach_executor(self):
        with patch.object(commands, "open_app", return_value={"message": "lansat"}) as opened:
            self.assertEqual(commands.process_app_command("Te rog deschide-mi Blocnotes"), "lansat")
        opened.assert_called_once_with("blocnotes")

    def test_conjugated_polite_command_is_recognized(self):
        with patch.object(commands, "open_app", return_value={"message": "lansat"}) as opened:
            self.assertEqual(commands.process_app_command("Poți să deschizi Calculatorul?"), "lansat")
        opened.assert_called_once_with("calculatorul")

    def test_top_level_command_dispatch_reaches_app_control(self):
        with patch.object(commands, "open_app", return_value={"message": "lansare cerută"}) as opened:
            self.assertEqual(commands.process_command("deschide notepad"), "lansare cerută")
        opened.assert_called_once_with("notepad")

    def test_running_command_reports_access_error(self):
        with patch.object(commands, "find_app", return_value=APP), \
             patch.object(commands, "check_app_running", return_value={"message": "nu am acces"}):
            self.assertEqual(commands.process_app_command("rulează notepad"), "nu am acces")

    def test_unknown_file_is_not_treated_as_shell_command(self):
        with patch.object(commands, "open_app", return_value={"message": "necunoscut"}) as opened:
            self.assertEqual(commands.process_app_command("deschide C:\\temp\\file.txt"), "necunoscut")
        opened.assert_called_once()

    def test_unrecognized_text_does_not_call_app_executor(self):
        with patch.object(commands, "open_app") as opened:
            self.assertIsNone(commands.process_app_command("explică-mi calculatorul"))
        opened.assert_not_called()


if __name__ == "__main__":
    unittest.main()
