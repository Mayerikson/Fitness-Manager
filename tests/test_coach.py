import importlib.util
import json
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 30)


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "streamlit não instalado")
class CoachTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "streamlit_nuvem"))
        import coach
        cls.coach = coach

    @classmethod
    def tearDownClass(cls):
        sys.path.remove(str(ROOT / "streamlit_nuvem"))

    def workouts(self, *ago, load=20, reps=12, rir=3, plan_day=None, sets=3):
        return [{"id": str(n), "date": (TODAY - timedelta(days=n)).isoformat(), "plan_day": plan_day,
                 "entries": [{"exercise": "Supino", "reps": reps, "loadKg": load, "rir": rir}] * sets} for n in ago]

    def advise(self, workouts, checkin=None):
        return self.coach.advise(workouts, {"exercise": "Supino", "sets": 3, "reps": "8-12"}, checkin, TODAY)

    def test_advice_follows_history_and_how_the_person_feels(self):
        ready = self.workouts(2, 5)
        self.assertEqual(self.advise([])["title"], "Descubra sua carga")
        self.assertEqual(self.advise(ready)["title"], "Pode subir um pouco")
        self.assertEqual(self.advise(self.workouts(2, 5, rir=1))["title"], "Mantenha a carga")
        self.assertEqual(self.advise(self.workouts(40))["title"], "Volte com calma")
        self.assertIsNone(self.advise(self.workouts(40))["load"])
        tired = self.advise(ready, {"feeling": 2, "pain": False, "sleep_hours": None})
        self.assertEqual((tired["title"], tired["sets"]), ("Dia mais leve", 2))
        self.assertEqual(self.advise(ready, {"feeling": 5, "pain": False, "sleep_hours": 4})["title"], "Dia mais leve")
        self.assertEqual(self.advise(ready, {"feeling": 5, "pain": True})["title"], "Sem aumento de carga hoje")

    def test_next_day_rotates_and_stays_during_the_day(self):
        items = self.coach.TEMPLATES["Corpo inteiro · 3 dias"]
        self.assertEqual(self.coach.next_day(items, [], TODAY), "A")
        self.assertEqual(self.coach.next_day(items, self.workouts(2, plan_day="A"), TODAY), "B")
        self.assertEqual(self.coach.next_day(items, self.workouts(2, plan_day="C"), TODAY), "A")
        self.assertEqual(self.coach.next_day(items, self.workouts(0, 2, plan_day="B"), TODAY), "B")

    def test_templates_are_valid_and_use_the_catalog(self):
        for name, items in self.coach.TEMPLATES.items():
            rows = [{"Dia": i["day"], "Exercício": i["exercise"], "Séries": i["sets"], "Repetições": i["reps"]} for i in items]
            self.assertEqual(self.coach.clean_plan(rows), items, name)
            self.assertLessEqual({i["exercise"] for i in items}, set(self.coach.CATALOG))
        self.assertEqual(len(self.coach.CATALOG), len(set(self.coach.CATALOG)))

    def test_plan_errors_name_the_line(self):
        good = {"Dia": "A", "Exercício": "Supino", "Séries": 3, "Repetições": "8 - 12"}
        self.assertEqual(self.coach.clean_plan([good, {"Dia": None}])[0]["reps"], "8-12")
        for change in ({"Dia": ""}, {"Séries": 0}, {"Séries": None}, {"Repetições": "muitas"}, {"Repetições": "12-8"}):
            with self.assertRaisesRegex(ValueError, "Linha 2"):
                self.coach.clean_plan([good, good | change])
        with self.assertRaises(ValueError):
            self.coach.clean_plan([])

    def test_review_reads_feedback(self):
        def checkins(feeling, pain=False):
            return [{"date": (TODAY - timedelta(days=n)).isoformat(), "feeling": feeling, "pain": pain} for n in range(3)]
        items = [{"day": "A", "exercise": "Supino", "sets": 3, "reps": "8-12"}]
        self.assertEqual(self.coach.review(self.workouts(1, 3), checkins(4), items, TODAY), [])
        self.assertIn("Cansaço acumulado", [t for t, _ in self.coach.review(self.workouts(1), checkins(2), items, TODAY)])
        self.assertIn("Dor nesta semana", [t for t, _ in self.coach.review([], checkins(4, True), items, TODAY)])
        self.assertIn("Supino parou de evoluir",
                      [t for t, _ in self.coach.review(self.workouts(1, 3, 5, 8, 10, 12), [], items, TODAY)])

    def test_ai_summary_has_only_the_last_four_weeks(self):
        text = self.coach.ai_summary(self.workouts(1, 40), [], None, TODAY)
        self.assertEqual(len(json.loads(text.rsplit("\n\n", 1)[1])["treinos"]), 1)

    def test_videos_match_the_phone(self):
        source = (ROOT / "academia_offline" / "core.js").read_text(encoding="utf-8")
        for name, link in self.coach.VIDEOS.items():
            self.assertIn(f'"{name}": "{link}"', source)


if __name__ == "__main__":
    unittest.main()
