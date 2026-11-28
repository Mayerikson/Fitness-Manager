from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fitness_manager.db import initialize, session
from fitness_manager.gym_pilot import (
    complete_workout, initialize_pilot, list_entries, list_workouts, save_set, summarize,
)
from fitness_manager.workouts import add_workout_entry, create_workout


class GymPilotTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = initialize(Path(temp.name) / "treinos.sqlite")
        with session(self.path) as conn:
            self.workout = create_workout(conn, "Treino piloto")

    def test_existing_workout_can_be_completed_and_reopened(self):
        with session(self.path) as conn:
            add_workout_entry(conn, self.workout, "Supino", 2, 10, load_kg=20)
        initialize_pilot(self.path)
        save_set(self.path, self.workout, "Supino", 8, 25)
        save_set(self.path, self.workout, "Remada", 12, 10)
        complete_workout(self.path, self.workout)
        with session(self.path) as conn:
            completed_at = list_workouts(conn)[0]["completed_at"]
        self.assertTrue(completed_at)

        initialize_pilot(self.path)
        complete_workout(self.path, self.workout)
        with self.assertRaisesRegex(ValueError, "concluído"):
            save_set(self.path, self.workout, "Supino", 8, 25)
        with session(self.path) as conn:
            self.assertEqual(list_workouts(conn)[0]["completed_at"], completed_at)
            summary = summarize(list_entries(conn, self.workout))
        self.assertEqual(summary["Supino"], {"series": 3, "repetições": 28, "cargas": [20, 25]})
        self.assertEqual(summary["Remada"]["repetições"], 12)

    def test_empty_workout_remains_open(self):
        initialize_pilot(self.path)
        with self.assertRaisesRegex(ValueError, "pelo menos"):
            complete_workout(self.path, self.workout)
        with session(self.path) as conn:
            self.assertIsNone(list_workouts(conn)[0]["completed_at"])
