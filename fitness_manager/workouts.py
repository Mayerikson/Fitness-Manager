"""Workout writes shared by the CLI and the gym pilot."""

from datetime import date
import sqlite3

from .contracts import validate_workout_entry


def create_workout(conn: sqlite3.Connection, session_name, *, performed_at=None,
                   duration_min=None, rpe=None, notes=None):
    row = conn.execute(
        "INSERT INTO workout_sessions(performed_at,session_name,duration_min,rpe,notes) VALUES(?,?,?,?,?)",
        (performed_at or date.today().isoformat(), session_name, duration_min, rpe, notes),
    )
    return row.lastrowid


def add_workout_entry(conn: sqlite3.Connection, session_id, exercise, sets, reps, *,
                      load_kg=None, rir=None, substitution_for=None, notes=None):
    validate_workout_entry(exercise, sets, reps, load_kg=load_kg, rir=rir)
    row = conn.execute(
        """INSERT INTO workout_entries(session_id,exercise,sets,reps,load_kg,rir,substitution_for,notes)
           VALUES(?,?,?,?,?,?,?,?)""",
        (session_id, exercise, sets, reps, load_kg, rir, substitution_for, notes),
    )
    return row.lastrowid
