import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 31)


def day(ago, **values):
    return {"date": (TODAY - timedelta(days=ago)).isoformat(), "feeling": 3, "pain": False, "pain_areas": [], "alert": False} | values


class SpecialistTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "streamlit_nuvem"))
        import especialistas
        cls.module = especialistas

    @classmethod
    def tearDownClass(cls):
        sys.path.remove(str(ROOT / "streamlit_nuvem"))

    def titles(self, checkins=(), profile=None, workouts=(), events=()):
        rows = self.module.referrals(profile, sorted(checkins, key=lambda c: c["date"], reverse=True), list(workouts), list(events), TODAY)
        return [(row["level"], row["title"]) for row in rows]

    def test_beginner_only_hears_about_the_trainer(self):
        self.assertEqual(self.titles(), [("good", "Peça para alguém conferir sua postura")])

    def test_pain_that_comes_back_asks_for_a_professional(self):
        knee = {"pain": True, "pain_areas": ["Joelho"]}
        self.assertIn(("soon", "Uma dor está voltando"), self.titles([day(1, **knee), day(5, **knee), day(9, **knee)]))
        self.assertNotIn(("soon", "Uma dor está voltando"), self.titles([day(1, **knee), day(2, **knee), day(3, **knee)]))  # dor muscular de poucos dias
        self.assertNotIn(("soon", "Uma dor está voltando"), self.titles([day(1, **knee), day(9, **knee), day(25, **knee)]))

    def test_serious_sign_comes_first_and_needs_a_later_clearance(self):
        rows = [day(3, alert=True, pain=True)]
        self.assertEqual(self.titles(rows)[0], ("now", "Você marcou um sinal grave"))
        old, new = ({"kind": "medical_ok", "created_at": (TODAY - timedelta(days=n)).isoformat() + "T10:00:00+00:00"} for n in (10, 1))
        self.assertEqual(self.titles(rows, events=[old])[0][0], "now")
        self.assertNotIn("now", [level for level, _ in self.titles(rows, events=[new])])

    def test_fast_weight_loss_is_noticed_even_when_it_is_the_goal(self):
        rows = [day(28, weight_kg=80), day(1, weight_kg=75.9)]
        self.assertIn(("soon", "Seu peso caiu rápido"), self.titles(rows, {"goal": "fat_loss"}))
        self.assertNotIn(("soon", "Seu peso caiu rápido"), self.titles([day(28, weight_kg=80), day(1, weight_kg=78)]))

    def test_tiredness_sleep_and_food(self):
        self.assertIn(("soon", "Seu corpo está pedindo atenção"), self.titles([day(n, feeling=2) for n in range(5)]))
        self.assertIn(("soon", "Seu corpo está pedindo atenção"), self.titles([day(n, sleep_hours=5) for n in range(5)]))
        self.assertNotIn(("soon", "Seu corpo está pedindo atenção"), self.titles([day(n, feeling=2) for n in range(4)]))
        self.assertIn(("good", "A alimentação pode ser o próximo passo"), self.titles(profile={"diet": "bad"}))

    def test_summary_has_only_what_the_person_wrote(self):
        rows = [day(1, pain=True, pain_areas=["Joelho"], weight_kg=80.5, sleep_hours=6, note="doeu na escada"), day(40, note="antiga")]
        text = self.module.visit_summary(None, rows, [], TODAY)
        self.assertIn("joelho (1)", text)
        self.assertIn("80,5 kg", text.replace(".", ","))
        self.assertIn("doeu na escada", text)
        self.assertNotIn("antiga", text)
        self.assertIn("Não é avaliação nem diagnóstico", text)


if __name__ == "__main__":
    unittest.main()
