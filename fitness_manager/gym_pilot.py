"""Persistent completion for the isolated Streamlit pilot database."""

from .db import initialize, session
from .workouts import add_workout_entry


def initialize_pilot(db_path):
    path = initialize(db_path)
    with session(path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS gym_workout_completions (
                session_id INTEGER PRIMARY KEY REFERENCES workout_sessions(id),
                completed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
            )
        """)
    return path


def list_workouts(conn):
    return conn.execute("""
        SELECT w.id, w.performed_at, g.completed_at
        FROM workout_sessions w
        LEFT JOIN gym_workout_completions g ON g.session_id = w.id
        ORDER BY w.id DESC
    """).fetchall()


def list_entries(conn, workout_id, include_rir=False):
    columns = "exercise, sets, reps, load_kg, rir" if include_rir else "exercise, sets, reps, load_kg"
    return conn.execute(
        f"SELECT {columns} FROM workout_entries WHERE session_id=? ORDER BY id",
        (workout_id,),
    ).fetchall()


def save_set(db_path, workout_id, exercise, reps, load, rir=None):
    with session(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute(
            "SELECT 1 FROM gym_workout_completions WHERE session_id=?", (workout_id,)
        ).fetchone():
            raise ValueError("Este treino já foi concluído.")
        add_workout_entry(conn, workout_id, exercise, 1, reps, load_kg=load, rir=rir)


def complete_workout(db_path, workout_id):
    with session(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute(
            "SELECT 1 FROM workout_entries WHERE session_id=? LIMIT 1", (workout_id,)
        ).fetchone():
            raise ValueError("Registre pelo menos uma série para concluir o treino.")
        conn.execute("""
            INSERT INTO gym_workout_completions(session_id) VALUES (?)
            ON CONFLICT(session_id) DO NOTHING
        """, (workout_id,))


def summarize(entries):
    summary = {}
    for row in entries:
        item = summary.setdefault(row["exercise"], {"series": 0, "repetições": 0, "cargas": []})
        item["series"] += row["sets"]
        item["repetições"] += row["sets"] * row["reps"]
        item["cargas"].append(row["load_kg"])
    return summary
