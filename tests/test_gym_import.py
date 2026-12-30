import copy
import json
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from fitness_manager.db import initialize, session
from fitness_manager.gym_import import import_workouts
from fitness_manager.gym_pilot import list_entries, list_workouts


class GymImportTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = initialize(Path(directory.name) / "treinos.sqlite")
        self.workout = {
            "id": str(uuid4()), "date": "2026-11-28",
            "completedAt": "2026-11-28T19:21:28.744Z",
            "entries": [{"exercise": "Supino reto com barra", "reps": 10, "loadKg": 10.5}],
        }

    def pack(self, *workouts):
        return json.dumps({
            "format": "fitness-manager-academia", "version": 1, "workouts": workouts,
        }).encode()

    def test_import_is_idempotent_and_preserves_the_workout(self):
        ids, duplicates, _ = import_workouts(self.db, self.pack(self.workout))
        self.assertEqual(duplicates, 0)
        self.assertEqual(import_workouts(self.db, self.pack(self.workout)), ([], 1, []))
        with session(self.db) as conn:
            workout, = list_workouts(conn)
            self.assertEqual(workout["performed_at"], self.workout["date"])
            self.assertEqual(workout["completed_at"], self.workout["completedAt"])
            self.assertEqual([tuple(row) for row in list_entries(conn, ids[0])],
                             [("Supino reto com barra", 1, 10, 10.5)])

    def import_bad_with_good(self, **changes):
        bad = copy.deepcopy(self.workout)
        bad["id"] = str(uuid4())
        bad["entries"][0].update(changes)
        result = import_workouts(self.db, self.pack(self.workout, bad))
        with session(self.db) as conn:
            self.assertEqual(len(list_workouts(conn)), 1)
        return result

    def test_invalid_workout_does_not_block_the_others(self):
        for changes in ({"loadKg": float("nan")}, {"loadKg": None}, {"reps": 301}, {"rir": 11}, {"exercise": 5}):
            with self.subTest(changes=changes):
                rejected, = self.import_bad_with_good(**changes).rejected
                self.assertIn("Treino 2 (2026-11-28)", rejected)

    def test_values_the_old_app_accepted_and_the_pc_refused(self):
        self.workout["entries"] = [{"exercise": "Abdominal", "reps": 120, "loadKg": 0},
                                   {"exercise": "Leg press", "reps": 5, "loadKg": 520}]
        self.assertEqual(import_workouts(self.db, self.pack(self.workout)).rejected, [])

    def test_unreadable_file_is_refused(self):
        for raw in (b"{", b"[]", json.dumps({"format": "outro", "version": 1, "workouts": [1]}).encode()):
            with self.assertRaisesRegex(ValueError, "Arquivo inv"):
                import_workouts(self.db, raw)

    def test_rir_from_v2_file_allows_progression(self):
        from datetime import date
        from fitness_manager.training_recommendations import suggest_training
        workouts = [{**self.workout, "id": str(uuid4()), "date": day,
                     "entries": [{"exercise": "Supino", "reps": 12, "loadKg": 20, "rir": 3}] * 2}
                    for day in ("2026-11-25", "2026-11-28")]
        raw = json.dumps({"format": "fitness-manager-academia", "version": 2, "workouts": workouts}).encode()
        self.assertEqual(len(import_workouts(self.db, raw).imported), 2)
        with session(self.db) as conn:
            result = suggest_training(conn, exercise="Supino", training_status="regular", today=date(2026, 11, 30))
        self.assertEqual(result["status"], "PROGRESSION_CANDIDATE")

    def test_v1_workout_exported_again_as_v2_is_a_duplicate(self):
        import_workouts(self.db, self.pack(self.workout))
        raw = json.dumps({"format": "fitness-manager-academia", "version": 2, "workouts": [self.workout]}).encode()
        self.assertEqual(import_workouts(self.db, raw).duplicates, 1)

    def test_changed_duplicate_is_reported_and_new_workout_is_saved(self):
        import_workouts(self.db, self.pack(self.workout))
        new = dict(self.workout, id=str(uuid4()))
        changed = dict(self.workout, date="2026-11-27")
        result = import_workouts(self.db, self.pack(new, changed))
        self.assertEqual(len(result.imported), 1)
        self.assertIn("dados diferentes", result.rejected[0])
        with session(self.db) as conn:
            self.assertEqual([row["performed_at"] for row in list_workouts(conn)], ["2026-11-28"] * 2)
