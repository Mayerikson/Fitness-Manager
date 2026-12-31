import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAS_STREAMLIT = importlib.util.find_spec("streamlit") is not None


@unittest.skipUnless(HAS_STREAMLIT, "streamlit não instalado")
class CloudPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "streamlit_nuvem"))
        import cloud
        cls.cloud = cloud

    @classmethod
    def tearDownClass(cls):
        sys.path.remove(str(ROOT / "streamlit_nuvem"))

    def test_secret_key_is_refused_before_any_request(self):
        with self.assertRaisesRegex(self.cloud.CloudError, "secreta"):
            self.cloud.Cloud("http://invalid.test", "sb_secret_" + "x", "a@b.c", "x")

    def test_load_history_groups_by_day(self):
        def workout(day, *loads):
            return {"date": day, "entries": [{"exercise": "Supino", "reps": 10, "loadKg": load} for load in loads]}
        rows = self.cloud.load_history([workout("2026-12-08", 25), workout("2026-12-01", 20, 22.5)], "Supino")
        self.assertEqual([(r["Data"], r["Maior carga (kg)"]) for r in rows], [("2026-12-01", 22.5), ("2026-12-08", 25)])
        self.assertEqual(rows[0]["Séries"], "10 × 20 kg, 10 × 22,5 kg")

    def test_weekly_counts_include_empty_weeks(self):
        rows = self.cloud.weekly_counts([{"date": "2026-12-28"}, {"date": "2026-12-27"}], date(2026, 12, 30), 3)
        self.assertEqual([(r["Semana"], r["Treinos"]) for r in rows],
                         [("14/12", 0), ("21/12", 1), ("28/12", 1)])

    def test_export_is_accepted_by_the_pc_and_matches_the_phone_file(self):
        from fitness_manager.db import initialize
        from fitness_manager.gym_import import import_workouts
        entry = {"exercise": "Supino", "reps": 10, "loadKg": 20, "rir": 3}
        ident = "11111111-1111-4111-8111-111111111111"
        phone = {"id": ident, "date": "2026-12-28", "completedAt": "2026-12-28T10:00:00.740Z", "entries": [entry]}
        moments = ("2026-12-28T10:00:00.74+00:00", "2026-12-28T07:00:00.74-03:00")
        panel = [{"id": ident, "date": "2026-12-28", "completed_at": moment, "entries": [entry]} for moment in moments]
        with tempfile.TemporaryDirectory() as temp:
            db = initialize(Path(temp) / "db.sqlite")
            raw = json.dumps({"format": "fitness-manager-academia", "version": 2, "workouts": [phone]}).encode()
            self.assertEqual(len(import_workouts(db, raw).imported), 1)
            again = import_workouts(db, self.cloud.export_document(panel).encode())
        self.assertEqual((again.duplicates, again.rejected), (2, []))

    def test_demo_opens_without_configuration(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / "streamlit_nuvem" / "app.py"), default_timeout=30).run()
        self.assertFalse(app.metric)
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric), 4)
        self.assertIn("fictícios", app.warning[0].value)
        next(b for b in app.button if b.label == "Salvar atividade").click().run()
        self.assertFalse(app.exception)
        self.assertTrue([t for t in app.text if t.value == "Bicicleta · 30 min · moderado"])
        next(b for b in app.button if b.label == "Apagar").click().run()
        self.assertFalse([t for t in app.text if "Bicicleta · 30" in t.value])


if __name__ == "__main__":
    unittest.main()
