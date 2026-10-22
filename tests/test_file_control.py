import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import file_control


class FileControlTests(unittest.TestCase):
    def setUp(self):
        file_control._PENDING_AUTHORIZATIONS.clear()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "date_utilizator"
        self.root.mkdir()
        self.config = self.base / "file_access.json"
        self.config.write_text(
            json.dumps({"allowed_directories": [str(self.root)]}),
            encoding="utf-8",
        )
        self.config_patch = patch.object(file_control, "CONFIG_PATH", self.config)
        self.config_patch.start()
        self.addCleanup(self.config_patch.stop)

    def test_multiple_absolute_allowed_directories_are_loaded(self):
        other = self.base / "al_doilea"
        other.mkdir()
        self.config.write_text(json.dumps({"allowed_directories": [
            str(self.root), str(other), str(self.root),
        ]}), encoding="utf-8")
        self.assertEqual(file_control.load_allowed_directories(), [self.root, other])

    def test_relative_path_is_ambiguous_when_it_exists_under_two_allowed_roots(self):
        other = self.base / "al_doilea"
        other.mkdir()
        (self.root / "acelasi.txt").write_text("unu", encoding="utf-8")
        (other / "acelasi.txt").write_text("doi", encoding="utf-8")
        self.config.write_text(json.dumps({"allowed_directories": [str(self.root), str(other)]}), encoding="utf-8")
        result = file_control.read_text_file("acelasi.txt")
        self.assertEqual(result["status"], "error")
        self.assertIn("ambiguă", result["message"])

    def test_invalid_or_missing_configuration_denies_access(self):
        self.config.write_text("{}", encoding="utf-8")
        result = file_control.list_directory(".")
        self.assertEqual(result["status"], "error")
        self.assertIn("Nu există directoare autorizate", result["message"])

    def test_listing_returns_files_and_directories(self):
        (self.root / "notite.txt").write_text("Salut", encoding="utf-8")
        (self.root / "rapoarte").mkdir()
        result = file_control.list_directory(str(self.root))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(
            [(entry["name"], entry["type"]) for entry in result["entries"]],
            [("notite.txt", "fișier"), ("rapoarte", "director")],
        )

    def test_relative_traversal_and_outside_absolute_path_are_denied(self):
        outside = self.base / "secret.txt"
        outside.write_text("secret", encoding="utf-8")
        for path in ("../secret.txt", str(outside)):
            with self.subTest(path=path):
                result = file_control.read_text_file(path)
                self.assertEqual(result["status"], "error")
                self.assertTrue(
                    "în afara directoarelor autorizate" in result["message"]
                    or "'..' nu sunt permise" in result["message"]
                )

    def test_reparse_point_in_target_path_is_denied(self):
        target = self.root / "notite.txt"
        target.write_text("secret", encoding="utf-8")
        original = file_control._is_reparse_point
        with patch.object(
            file_control, "_is_reparse_point",
            side_effect=lambda path: Path(path) == target or original(path),
        ):
            result = file_control.read_text_file(str(target))
        self.assertEqual(result["status"], "error")
        self.assertIn("link simbolic sau junction", result["message"])

    def test_listing_marks_links_without_following_them(self):
        target = self.base / "outside"
        target.mkdir()
        (target / "secret.txt").write_text("secret", encoding="utf-8")
        link = self.root / "link"
        try:
            link.symlink_to(target, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Crearea de symlink nu este permisă în acest mediu")
        result = file_control.list_directory(str(self.root))
        self.assertEqual(result["status"], "ok")
        self.assertIn({"name": "link", "type": "link_refuzat"}, result["entries"])

    def test_search_matches_names_recursively_and_skips_links(self):
        nested = self.root / "subfolder"
        nested.mkdir()
        (nested / "Buget_2026.pdf").write_bytes(b"pdf")
        result = file_control.search_files("buget", str(self.root))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["matches"], [str(nested / "Buget_2026.pdf")])

    def test_search_stops_at_configured_recursive_entry_limit(self):
        for name in ("one.txt", "two.txt", "three.txt"):
            (self.root / name).write_text("", encoding="utf-8")
        self.config.write_text(json.dumps({
            "allowed_directories": [str(self.root)],
            "max_recursive_entries": 1,
        }), encoding="utf-8")
        result = file_control.search_files(".txt", str(self.root))
        self.assertIn("limita configurată", result["message"])
        self.assertLessEqual(len(result["matches"]), 1)

    def test_reads_utf8_text_but_refuses_binary_and_large_files(self):
        text_file = self.root / "text.txt"
        text_file.write_text("Bună ziua", encoding="utf-8")
        self.assertEqual(file_control.read_text_file(str(text_file))["content"], "Bună ziua")
        binary = self.root / "binary.bin"
        binary.write_bytes(b"\xff\x00")
        self.assertIn("nu este text UTF-8", file_control.read_text_file(str(binary))["message"])
        large = self.root / "mare.txt"
        large.write_bytes(b"a" * (file_control.MAX_TEXT_BYTES + 1))
        self.assertIn("depășește limita", file_control.read_text_file(str(large))["message"])

    def test_read_limit_can_be_configured(self):
        target = self.root / "small-limit.txt"
        target.write_text("123", encoding="utf-8")
        self.config.write_text(json.dumps({
            "allowed_directories": [str(self.root)],
            "max_text_bytes": 2,
        }), encoding="utf-8")
        self.assertIn("2 bytes", file_control.read_text_file(str(target))["message"])

    def test_create_file_directory_and_append_text(self):
        new_dir = self.root / "proiect" / "note"
        created_dir = file_control.create_directory(str(new_dir))
        self.assertEqual(created_dir["status"], "ok")
        file_path = new_dir / "idei.txt"
        created_file = file_control.create_file(str(file_path), "Prima linie")
        self.assertEqual(created_file["status"], "ok")
        self.assertEqual(file_control.create_file(str(file_path))["status"], "error")
        appended = file_control.append_text(str(file_path), "\nA doua linie")
        self.assertEqual(appended["status"], "ok")
        self.assertEqual(file_control.read_text_file(str(file_path))["content"],
                         "Prima linie\nA doua linie")

    def test_append_refuses_non_utf8_binary_files(self):
        target = self.root / "binary.txt"
        target.write_bytes(b"\xff\x00")
        result = file_control.append_text(str(target), "text")
        self.assertEqual(result["status"], "error")
        self.assertEqual(target.read_bytes(), b"\xff\x00")

    def test_replace_requires_exact_single_use_confirmation(self):
        target = self.root / "notes.txt"
        target.write_text("vechi", encoding="utf-8")
        preview = file_control.request_replace_text(str(target), "nou")
        self.assertEqual(preview["status"], "confirmation_required")
        self.assertEqual(target.read_text(encoding="utf-8"), "vechi")
        self.assertEqual(file_control.confirm_authorization("da")["status"], "error")
        confirmed = file_control.confirm_authorization(preview["confirmation"])
        self.assertEqual(confirmed["status"], "ok")
        self.assertEqual(target.read_text(encoding="utf-8"), "nou")
        self.assertNotEqual(file_control.confirm_authorization(preview["confirmation"])["status"], "ok")

    def test_changed_target_invalidates_overwrite_authorization(self):
        target = self.root / "notes.txt"
        target.write_text("original", encoding="utf-8")
        preview = file_control.request_replace_text(str(target), "înlocuit")
        target.write_text("modificat între timp", encoding="utf-8")
        result = file_control.confirm_authorization(preview["confirmation"])
        self.assertEqual(result["status"], "changed")
        self.assertEqual(target.read_text(encoding="utf-8"), "modificat între timp")

    def test_delete_requires_exact_confirmation_and_recycles_only_after_it(self):
        target = self.root / "to_delete.txt"
        target.write_text("temporary test data", encoding="utf-8")
        preview = file_control.request_delete(str(target))
        self.assertEqual(preview["status"], "confirmation_required")
        self.assertIn(str(target), preview["message"])
        self.assertIn("1 fișier", preview["message"])
        self.assertTrue(target.exists())
        with patch.object(file_control, "_send_to_recycle_bin", side_effect=lambda path: path.unlink()):
            result = file_control.confirm_authorization(preview["confirmation"])
        self.assertEqual(result["status"], "ok")
        self.assertFalse(target.exists())
        self.assertNotEqual(file_control.confirm_authorization(preview["confirmation"])["status"], "ok")

    def test_recursive_delete_preview_counts_children_and_invalidates_changes(self):
        folder = self.root / "Test"
        (folder / "subfolder").mkdir(parents=True)
        (folder / "a.txt").write_text("a", encoding="utf-8")
        (folder / "subfolder" / "b.txt").write_text("b", encoding="utf-8")
        preview = file_control.request_delete(str(folder))
        self.assertIn("2 fișiere, 1 subdirectoare", preview["message"])
        (folder / "nou.txt").write_text("schimbare", encoding="utf-8")
        result = file_control.confirm_authorization(preview["confirmation"])
        self.assertEqual(result["status"], "changed")
        self.assertTrue(folder.exists())

    def test_confirmation_expires_and_permanent_delete_is_disabled_by_default(self):
        target = self.root / "expires.txt"
        target.write_text("temp", encoding="utf-8")
        with patch.object(file_control.time, "monotonic", side_effect=[10.0, 131.0]):
            preview = file_control.request_delete(str(target))
            result = file_control.confirm_authorization(preview["confirmation"])
        self.assertEqual(result["status"], "expired")
        self.assertTrue(target.exists())
        permanent = file_control.request_delete(str(target), permanent=True)
        self.assertEqual(permanent["status"], "error")
        self.assertTrue(target.exists())

    def test_copy_move_and_rename_reject_existing_destination(self):
        source = self.root / "sursa.txt"
        source.write_text("data", encoding="utf-8")
        copied = self.root / "copie.txt"
        self.assertEqual(file_control.copy_path(str(source), str(copied))["status"], "ok")
        self.assertEqual(copied.read_text(encoding="utf-8"), "data")
        self.assertEqual(file_control.copy_path(str(source), str(copied))["status"], "error")
        moved = self.root / "mutat.txt"
        self.assertEqual(file_control.move_path(str(source), str(moved))["status"], "ok")
        renamed = self.root / "redenumit.txt"
        self.assertEqual(file_control.rename_path(str(moved), str(renamed))["status"], "ok")
        self.assertFalse(source.exists())
        self.assertTrue(renamed.exists())

    def test_move_error_preserves_source_and_reports_failure(self):
        source = self.root / "pastrat.txt"
        destination = self.root / "dest.txt"
        source.write_text("păstrează", encoding="utf-8")
        with patch.object(file_control, "_rename_without_replacement", side_effect=PermissionError("denied")):
            result = file_control.move_path(str(source), str(destination))
        self.assertEqual(result["status"], "error")
        self.assertEqual(source.read_text(encoding="utf-8"), "păstrează")
        self.assertFalse(destination.exists())

    def test_cross_volume_move_reports_both_copies_if_source_removal_fails(self):
        source = self.root / "cross-source.txt"
        destination = self.root / "cross-destination.txt"
        source.write_text("same data", encoding="utf-8")
        calls = 0

        def simulated_move(src, dest):
            nonlocal calls
            calls += 1
            if calls == 1:
                error = OSError("simulated cross-volume move")
                error.winerror = 17
                raise error
            Path(src).rename(dest)

        original_unlink = Path.unlink

        def fail_source_unlink(path, *args, **kwargs):
            if Path(path) == source:
                raise PermissionError("source is locked")
            return original_unlink(path, *args, **kwargs)

        with patch.object(file_control, "_rename_without_replacement", side_effect=simulated_move), \
             patch.object(Path, "unlink", fail_source_unlink):
            result = file_control.move_path(str(source), str(destination))
        self.assertEqual(result["status"], "partial")
        self.assertIn("ambele au fost păstrate", result["message"])
        self.assertTrue(source.exists())
        self.assertTrue(destination.exists())

    def test_mutation_rejects_reparse_point_in_parent(self):
        linked_parent = self.root / "legatura" 
        linked_parent.mkdir()
        original = file_control._is_reparse_point
        with patch.object(
            file_control, "_is_reparse_point",
            side_effect=lambda path: Path(path) == linked_parent or original(path),
        ):
            result = file_control.create_file(str(linked_parent / "nou.txt"))
        self.assertEqual(result["status"], "error")
        self.assertFalse((linked_parent / "nou.txt").exists())

    def test_recursive_copy_preserves_tree_and_partial_copy_is_cleaned(self):
        source = self.root / "sursa"
        (source / "subfolder").mkdir(parents=True)
        (source / "subfolder" / "text.txt").write_text("text", encoding="utf-8")
        destination = self.root / "copie"
        result = file_control.copy_path(str(source), str(destination))
        self.assertEqual(result["status"], "ok")
        self.assertEqual((destination / "subfolder" / "text.txt").read_text(encoding="utf-8"), "text")

        another_destination = self.root / "copie-partiala"
        def fail_after_partial_copy(_source, staging, symlinks=True):
            Path(staging).mkdir()
            (Path(staging) / "partial.tmp").write_text("partial", encoding="utf-8")
            raise OSError("simulated partial copy")
        with patch.object(file_control.shutil, "copytree", side_effect=fail_after_partial_copy):
            failed = file_control.copy_path(str(source), str(another_destination))
        self.assertEqual(failed["status"], "error")
        self.assertFalse(another_destination.exists())
        self.assertEqual(list(self.root.glob(".orion-copy-*.tmp")), [])

    def test_recursive_limit_blocks_large_tree_before_operation(self):
        folder = self.root / "mare"
        folder.mkdir()
        (folder / "one.txt").write_text("1", encoding="utf-8")
        (folder / "two.txt").write_text("2", encoding="utf-8")
        config = {"allowed_directories": [str(self.root)], "max_recursive_entries": 2}
        self.config.write_text(json.dumps(config), encoding="utf-8")
        preview = file_control.request_delete(str(folder))
        self.assertEqual(preview["status"], "error")
        self.assertIn("limita de 2 elemente", preview["message"])
        self.assertTrue(folder.exists())

    def test_permanent_delete_uses_separate_exact_confirmation_when_enabled(self):
        target = self.root / "temporary.txt"
        target.write_text("test temporary only", encoding="utf-8")
        self.config.write_text(json.dumps({
            "allowed_directories": [str(self.root)],
            "allow_permanent_delete": True,
        }), encoding="utf-8")
        preview = file_control.request_delete(str(target), permanent=True)
        self.assertIn("ȘTERGEREA DEFINITIVĂ", preview["confirmation"])
        result = file_control.confirm_authorization(preview["confirmation"])
        self.assertEqual(result["status"], "ok")
        self.assertFalse(target.exists())

    def test_mutations_reject_traversal_and_protected_code(self):
        for operation in (
            lambda: file_control.create_file("../outside.txt"),
            lambda: file_control.create_directory("../outside"),
        ):
            self.assertEqual(operation()["status"], "error")
        with self.assertRaises(file_control.FileControlError):
            file_control._ensure_not_protected(file_control.BASE_DIR / "core")


if __name__ == "__main__":
    unittest.main()
