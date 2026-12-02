import unittest
from pathlib import Path
import tempfile

from fitness_manager.db import initialize, session
from fitness_manager.training_recommendations import save_suggestion, suggest_training
from fitness_manager.workouts import create_workout, add_workout_entry


class TrainingRecommendationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = initialize(Path(self.temp.name) / "fitness.sqlite")

    def tearDown(self):
        self.temp.cleanup()

    def test_new_user_gets_baseline_without_invented_load(self):
        with session(self.db) as conn:
            result = suggest_training(conn, exercise="Supino", training_status="new")
            self.assertEqual(result["status"], "NEEDS_BASELINE")
            self.assertIsNone(result["plan"]["load_kg"])
            self.assertIn("aquecimento", result["plan"]["load_selection"])

    def test_returning_user_gets_conservative_start(self):
        with session(self.db) as conn:
            result = suggest_training(conn, exercise="Supino", training_status="returning", days_off=45)
            self.assertEqual(result["status"], "CONSERVATIVE_RETURN")
            self.assertIsNone(result["plan"]["load_kg"])
            self.assertEqual(result["plan"]["sets"], "1-2")

    def test_pain_blocks_recommendation_and_is_not_saved(self):
        with session(self.db) as conn:
            result = suggest_training(conn, exercise="Supino", training_status="regular", pain_or_symptoms=True)
            self.assertEqual(result["status"], "BLOCKED")
            self.assertIsNone(save_suggestion(conn, result))

    def test_progression_requires_two_sessions_with_rir(self):
        with session(self.db) as conn:
            for day in ("2026-11-20", "2026-11-27"):
                sid = create_workout(conn, "A", performed_at=day)
                add_workout_entry(conn, sid, "Supino", 3, 12, load_kg=20, rir=3)
            result = suggest_training(conn, exercise="Supino", training_status="regular")
            self.assertEqual(result["status"], "PROGRESSION_CANDIDATE")
            self.assertEqual(result["plan"]["load_kg"], 20)
            decision_id = save_suggestion(conn, result)
            row = conn.execute("SELECT approval_status,domain FROM plan_decisions WHERE id=?", (decision_id,)).fetchone()
            self.assertEqual(tuple(row), ("proposed", "training"))

    def test_missing_rir_never_authorizes_progression(self):
        with session(self.db) as conn:
            for day in ("2026-11-20", "2026-11-27"):
                sid = create_workout(conn, "A", performed_at=day)
                add_workout_entry(conn, sid, "Supino", 3, 10, load_kg=20, rir=None)
            result = suggest_training(conn, exercise="Supino", training_status="regular")
            self.assertEqual(result["status"], "MAINTAIN_AND_OBSERVE")

if __name__ == "__main__":
    unittest.main()
