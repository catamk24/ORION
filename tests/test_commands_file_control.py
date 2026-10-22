import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import commands, file_control


class FileCommandIntegrationTests(unittest.TestCase):
    def setUp(self):
        file_control._PENDING_AUTHORIZATIONS.clear()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = self.root / "file_access.json"
        self.config.write_text(json.dumps({"allowed_directories": [str(self.root)]}), encoding="utf-8")
        self.config_patch = patch.object(file_control, "CONFIG_PATH", self.config)
        self.config_patch.start()
        self.addCleanup(self.config_patch.stop)

    def test_list_search_and_read_commands_keep_original_path_spelling(self):
        notes = self.root / "Notite Mixte.txt"
        notes.write_text("Conținut românesc", encoding="utf-8")
        listing = commands.process_command(f"listează fișierele din {self.root}")
        self.assertIn("Notite Mixte.txt", listing)
        search = commands.process_command(f"caută fișierele cu mixte în {self.root}")
        self.assertIn(str(notes), search)
        reading = commands.process_command("citește fișierul Notite Mixte.txt")
        self.assertEqual(reading, "Conținut românesc")

    def test_explicit_unknown_file_path_is_refused_locally(self):
        answer = commands.process_command("citește fișierul D:\\secret.txt")
        self.assertIn("în afara directoarelor autorizate", answer)

    def test_app_control_still_routes_to_existing_executor(self):
        with patch.object(commands, "open_app", return_value={"message": "lansare cerută"}) as opened:
            answer = commands.process_command("deschide notepad")
        self.assertEqual(answer, "lansare cerută")
        opened.assert_called_once_with("notepad")

    def test_web_search_and_weather_routes_remain_available(self):
        result = {"title": "Rezultat", "snippet": "Fragment", "url": "https://example.test"}
        with patch.object(commands, "search_web", return_value=[result]), \
             patch.object(commands, "ask_ai", return_value=iter(["Răspuns local."])):
            web_answer = commands.process_command("caută python")
        self.assertIn("Răspuns local.", web_answer)
        self.assertIn("https://example.test", web_answer)
        with patch.object(commands, "get_weather", return_value=None):
            weather_answer = commands.process_command("vremea în Narnia")
        self.assertIn("Nu am găsit localitatea", weather_answer)

    def test_natural_create_append_replace_copy_move_and_rename_commands(self):
        self.assertIn("Am creat directorul", commands.process_command('creează folderul "proiect/note"'))
        self.assertIn(
            "Am creat fișierul",
            commands.process_command('creează fișierul "proiect/note/idei.txt" cu textul "Prima linie"'),
        )
        self.assertIn(
            "Am adăugat text",
            commands.process_command('adaugă textul "A doua linie" la fișierul "proiect/note/idei.txt"'),
        )
        replace_prompt = commands.process_command(
            'înlocuiește conținutul fișierului "proiect/note/idei.txt" cu "Conținut nou"'
        )
        self.assertIn("Previzualizare", replace_prompt)
        phrase = replace_prompt.split("trimite exact: ", 1)[1].splitlines()[0]
        self.assertIn("Am înlocuit conținutul", commands.process_command(phrase))

        folder_copy = self.root / "proiect" / "copie-note"
        self.assertIn(
            "Am copiat",
            commands.process_command('copiază "proiect/note" în "proiect/copie-note"'),
        )
        folder_move = self.root / "proiect" / "mutat-note"
        self.assertIn(
            "Am mutat",
            commands.process_command('mută "proiect/copie-note" în "proiect/mutat-note"'),
        )
        folder_rename = self.root / "proiect" / "redenumit-note"
        self.assertIn(
            "Am redenumit",
            commands.process_command('redenumește "proiect/mutat-note" în "proiect/redenumit-note"'),
        )
        self.assertTrue((folder_rename / "idei.txt").exists())

        source = self.root / "proiect" / "note" / "idei.txt"
        copy = self.root / "copie.txt"
        self.assertIn("Am copiat", commands.process_command(f'copiază "{source}" în "{copy}"'))
        moved = self.root / "mutat.txt"
        self.assertIn("Am mutat", commands.process_command(f'mută "{copy}" în "{moved}"'))
        renamed = self.root / "redenumit.txt"
        self.assertIn("Am redenumit", commands.process_command(f'redenumește "{moved}" în "{renamed}"'))
        self.assertTrue(renamed.exists())

    def test_delete_phrase_needs_executor_confirmation_and_changes_only_after_it(self):
        target = self.root / "șterge-mă.txt"
        target.write_text("doar test", encoding="utf-8")
        prompt = commands.process_command(f'șterge fișierul "{target}"')
        self.assertIn("Țintă exactă", prompt)
        self.assertTrue(target.exists())
        self.assertIn("nu autorizează operația", commands.process_command("da"))
        self.assertTrue(target.exists())
        phrase = prompt.split("trimite exact: ", 1)[1].splitlines()[0]
        with patch.object(file_control, "_send_to_recycle_bin", side_effect=lambda path: path.unlink()):
            result = commands.process_command(phrase)
        self.assertIn("Am mutat ținta în Coșul de reciclare", result)
        self.assertFalse(target.exists())

    def test_permanent_delete_command_is_refused_by_default(self):
        target = self.root / "pastrat.txt"
        target.write_text("nu șterge", encoding="utf-8")
        response = commands.process_command(f'șterge definitiv fișierul "{target}"')
        self.assertIn("dezactivată în configurație", response)
        self.assertTrue(target.exists())

    def test_explicit_refusal_cancels_pending_delete(self):
        target = self.root / "anulat.txt"
        target.write_text("keep", encoding="utf-8")
        preview = commands.process_command(f'șterge fișierul "{target}"')
        self.assertIn("Am anulat confirmările", commands.process_command("nu"))
        confirmation = preview.split("trimite exact: ", 1)[1].splitlines()[0]
        self.assertIn("Nu există o confirmare exactă", commands.process_command(confirmation))
        self.assertTrue(target.exists())

    def test_recursive_folder_delete_command_previews_counts_before_confirmation(self):
        folder = self.root / "Test"
        (folder / "subfolder").mkdir(parents=True)
        (folder / "one.txt").write_text("1", encoding="utf-8")
        (folder / "subfolder" / "two.txt").write_text("2", encoding="utf-8")
        prompt = commands.process_command(f'șterge folderul "{folder}"')
        self.assertIn("2 fișiere, 1 subdirectoare", prompt)
        self.assertTrue(folder.exists())
        phrase = prompt.split("trimite exact: ", 1)[1].splitlines()[0]

        def recycle_tree(target):
            import shutil
            shutil.rmtree(target)

        with patch.object(file_control, "_send_to_recycle_bin", side_effect=recycle_tree):
            result = commands.process_command(phrase)
        self.assertIn("Am mutat ținta în Coșul de reciclare", result)
        self.assertFalse(folder.exists())


if __name__ == "__main__":
    unittest.main()
