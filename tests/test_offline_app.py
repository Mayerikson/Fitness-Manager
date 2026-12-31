"""Mantém o app offline (JavaScript) alinhado com o motor Python."""
import re
import unittest
from pathlib import Path

from fitness_manager import contracts

APP = Path(__file__).resolve().parents[1] / "academia_offline"


class OfflineAppTests(unittest.TestCase):
    def test_limits_match_the_python_contract(self):
        source = (APP / "core.js").read_text(encoding="utf-8")
        limits = {key: int(value) for key, value in re.findall(r"(max\w+): (\d+)", source)}
        self.assertEqual(limits["maxReps"], contracts.MAX_REPS)
        self.assertEqual(limits["maxLoadKg"], contracts.MAX_LOAD_KG)
        self.assertEqual(limits["maxRir"], contracts.MAX_RIR)
        self.assertLessEqual(limits["maxExerciseChars"], contracts.MAX_EXERCISE_CHARS)

    def test_videos_match_the_pc_screen(self):
        def links(path):
            return dict(re.findall(r'"([^"]+)": "(https://youtu\.be/[^"]+)"', path.read_text(encoding="utf-8")))
        phone = links(APP / "core.js")
        self.assertEqual(len(phone), 3)
        self.assertEqual(phone, links(APP.parent / "ui_streamlit" / "app.py"))

    def test_service_worker_caches_every_file_of_the_page(self):
        page = "".join((APP / name).read_text(encoding="utf-8") for name in ("index.html", "nova-senha.html"))
        worker = (APP / "sw.js").read_text(encoding="utf-8")
        for path in re.findall(r'(?:src|href)="(\./[^"]+)"', page):
            self.assertTrue((APP / path).is_file(), path)
            self.assertIn(f'"{path}"', worker)
        self.assertIn('"./nova-senha.html"', worker)


if __name__ == "__main__":
    unittest.main()
