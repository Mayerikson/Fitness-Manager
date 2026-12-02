import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fitness_manager.db import initialize, session
from fitness_manager.observability import new_run_id, record_execution_event


class ObservabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "fitness.sqlite"
        initialize(self.db)

    def tearDown(self):
        self.temp.cleanup()

    def test_event_persists_metadata_without_free_text(self):
        run_id = new_run_id("tg")
        with session(self.db) as conn:
            event_id = record_execution_event(
                conn, run_id=run_id, component="ingestion", action="parse_text",
                status="PASS", reason_code="supported_payload", duration_ms=12,
                details={"payload_type": "measurement", "message_chars": 18,
                         "message_text": "peso 72,4 kg", "transcript": "private transcript",
                         "record_id": 7},
            )
        with session(self.db) as conn:
            row = conn.execute("SELECT * FROM execution_events WHERE id=?", (event_id,)).fetchone()
        details = json.loads(row["details_json"])
        self.assertEqual(details, {"payload_type": "measurement", "message_chars": 18, "record_id": 7,
                                   "contract_version": "fitness.execution-event.v1"})
        self.assertNotIn("peso", row["details_json"])
        self.assertNotIn("transcript", row["details_json"])
        self.assertEqual(row["run_id"], run_id)

    def test_events_are_append_only(self):
        with session(self.db) as conn:
            record_execution_event(
                conn, run_id=new_run_id(), component="telegram", action="message_received",
                status="PASS", reason_code="allowlisted_private_message",
            )
        with self.assertRaises(sqlite3.IntegrityError):
            with session(self.db) as conn:
                conn.execute("UPDATE execution_events SET status='FAIL' WHERE id=1")
        with self.assertRaises(sqlite3.IntegrityError):
            with session(self.db) as conn:
                conn.execute("DELETE FROM execution_events WHERE id=1")

    def test_unknown_status_and_freeform_reason_are_rejected(self):
        with session(self.db) as conn:
            with self.assertRaises(ValueError):
                record_execution_event(
                    conn, run_id=new_run_id(), component="telegram", action="message_received",
                    status="DONE", reason_code="completed",
                )
            with self.assertRaises(ValueError):
                record_execution_event(
                    conn, run_id=new_run_id(), component="telegram", action="message_received",
                    status="PASS", reason_code="private user text",
                )


if __name__ == "__main__":
    unittest.main()
