import os
import json
import shutil
import tempfile
import unittest
import sys
from io import StringIO
from unittest.mock import patch

import save_manager


class TestSaveManager(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "test_database.json")
        self.dummy_save = os.path.join(self.test_dir, "test_save.sav")
        with open(self.dummy_save, "wb") as f:
            f.write(b"DUMMY_SAVE_DATA_12345")

        self.initial_db = {
            "version": "1.0.0",
            "name": "Test Save Database",
            "entries": [
                {
                    "id": "TEST-001",
                    "title": "Test Game",
                    "platform": "Game Boy Advance",
                    "platform_code": "gba",
                    "region": "USA",
                    "path": self.dummy_save,
                    "filename": "test_save.sav",
                    "file_size": os.path.getsize(self.dummy_save),
                    "checksums": {
                        "sha256": save_manager.compute_checksums(self.dummy_save)[0],
                        "md5": save_manager.compute_checksums(self.dummy_save)[1],
                    },
                    "compatible_emulators": ["mGBA", "VBA-M"],
                    "notes": "Initial test entry",
                    "updated_at": "2026-01-01T00:00:00Z"
                }
            ]
        }
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump(self.initial_db, f)

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_compute_checksums(self):
        sha256, md5 = save_manager.compute_checksums(self.dummy_save)
        self.assertEqual(len(sha256), 64)
        self.assertEqual(len(md5), 32)

    def test_cmd_list(self):
        args = save_manager.argparse.Namespace(
            db=self.db_path,
            platform=None,
            query=None
        )
        with patch("sys.stdout", new=StringIO()) as fake_out:
            save_manager.cmd_list(args)
            output = fake_out.getvalue()
            self.assertIn("Test Game", output)
            self.assertIn("TEST-001", output)

    def test_cmd_info(self):
        args = save_manager.argparse.Namespace(
            db=self.db_path,
            identifier="TEST-001"
        )
        with patch("sys.stdout", new=StringIO()) as fake_out:
            save_manager.cmd_info(args)
            output = fake_out.getvalue()
            self.assertIn("Title:       Test Game", output)
            self.assertIn("Game Boy Advance", output)

    def test_cmd_validate_success(self):
        args = save_manager.argparse.Namespace(
            db=self.db_path
        )
        with patch("sys.stdout", new=StringIO()) as fake_out:
            save_manager.cmd_validate(args)
            output = fake_out.getvalue()
            self.assertIn("[OK]   Test Game", output)

    def test_cmd_add(self):
        new_save = os.path.join(self.test_dir, "new_game.sav")
        with open(new_save, "wb") as f:
            f.write(b"NEW_GAME_SAVE_DATA")

        args = save_manager.argparse.Namespace(
            db=self.db_path,
            id="TEST-002",
            title="New Game Title",
            file_path=new_save,
            platform_code="snes",
            platform="Super Nintendo",
            region="EUR",
            emulators="Snes9x,bsnes",
            notes="New save notes"
        )

        save_manager.cmd_add(args)

        db = save_manager.load_database(self.db_path)
        self.assertEqual(len(db["entries"]), 2)
        added = [e for e in db["entries"] if e["id"] == "TEST-002"][0]
        self.assertEqual(added["title"], "New Game Title")
        self.assertEqual(added["compatible_emulators"], ["Snes9x", "bsnes"])

    def test_cmd_export(self):
        export_dest = os.path.join(self.test_dir, "exported.sav")
        args = save_manager.argparse.Namespace(
            db=self.db_path,
            identifier="TEST-001",
            destination=export_dest
        )
        save_manager.cmd_export(args)
        self.assertTrue(os.path.exists(export_dest))
        with open(export_dest, "rb") as f:
            self.assertEqual(f.read(), b"DUMMY_SAVE_DATA_12345")

    def test_cmd_import(self):
        import_src = os.path.join(self.test_dir, "imported.sav")
        with open(import_src, "wb") as f:
            f.write(b"UPDATED_SAVE_DATA_67890")

        args = save_manager.argparse.Namespace(
            db=self.db_path,
            identifier="TEST-001",
            source=import_src
        )
        save_manager.cmd_import(args)

        with open(self.dummy_save, "rb") as f:
            self.assertEqual(f.read(), b"UPDATED_SAVE_DATA_67890")

        db = save_manager.load_database(self.db_path)
        updated_sha256 = save_manager.compute_checksums(self.dummy_save)[0]
        self.assertEqual(db["entries"][0]["checksums"]["sha256"], updated_sha256)


if __name__ == "__main__":
    unittest.main()
