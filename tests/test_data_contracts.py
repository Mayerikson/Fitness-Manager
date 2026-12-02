import unittest
import tempfile
from pathlib import Path

from fitness_manager.contracts import validate_workout_entry
from fitness_manager.db import initialize, session
from fitness_manager.workouts import create_workout, add_workout_entry


class DataContractTests(unittest.TestCase):
    def test_workout_entry_contract_rejects_invalid_ranges(self):
        with self.assertRaises(ValueError):
            validate_workout_entry("", 3, 10)
        with self.assertRaises(ValueError):
            validate_workout_entry("Supino", 0, 10)
        with self.assertRaises(ValueError):
            validate_workout_entry("Supino", 3, 10, load_kg=float("nan"))
        with self.assertRaises(ValueError):
            validate_workout_entry("Supino", 3, 10, rir=11)

    def test_workout_write_uses_contract(self):
        with tempfile.TemporaryDirectory() as temp:
            db = initialize(Path(temp) / "db.sqlite")
            with session(db) as conn:
                sid = create_workout(conn, "A")
                with self.assertRaises(ValueError):
                    add_workout_entry(conn, sid, "Supino", 0, 10)

if __name__ == "__main__":
    unittest.main()
