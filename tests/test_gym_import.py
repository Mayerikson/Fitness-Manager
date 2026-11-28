import copy
import json
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from fitness_manager.db import session
from fitness_manager.gym_import import import_workouts
from fitness_manager.gym_pilot import initialize_pilot, list_entries, list_workouts


class GymImportTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = initialize_pilot(Path(directory.name) / "treinos.sqlite")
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
        ids, duplicates = import_workouts(self.db, self.pack(self.workout))
        self.assertEqual(duplicates, 0)
        self.assertEqual(import_workouts(self.db, self.pack(self.workout)), ([], 1))
        with session(self.db) as conn:
            workout, = list_workouts(conn)
            self.assertEqual(workout["performed_at"], self.workout["date"])
            self.assertEqual(workout["completed_at"], self.workout["completedAt"])
            self.assertEqual([tuple(row) for row in list_entries(conn, ids[0])],
                             [("Supino reto com barra", 1, 10, 10.5)])

    def test_malformed_batch_writes_nothing(self):
        invalid = copy.deepcopy(self.workout)
        invalid["entries"][0]["loadKg"] = float("nan")
        with self.assertRaises(ValueError):
            import_workouts(self.db, self.pack(self.workout, invalid))
        with session(self.db) as conn:
            self.assertFalse(list_workouts(conn))

    def test_duplicate_with_changed_content_rolls_back_new_workouts(self):
        import_workouts(self.db, self.pack(self.workout))
        new = dict(self.workout, id=str(uuid4()))
        changed = dict(self.workout, date="2026-11-27")
        with self.assertRaisesRegex(ValueError, "dados diferentes"):
            import_workouts(self.db, self.pack(new, changed))
        with session(self.db) as conn:
            self.assertEqual(len(list_workouts(conn)), 1)
