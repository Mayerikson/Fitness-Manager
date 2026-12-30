"""Gym mode: open/completed workouts, set logging and the pilot-database import."""

import hashlib
import json
from uuid import NAMESPACE_URL, uuid5

from .db import session
from .workouts import add_workout_entry, create_workout


def list_workouts(conn):
    return conn.execute("""
        SELECT w.id, w.performed_at, w.session_name, g.completed_at
        FROM workout_sessions w
        LEFT JOIN gym_workout_completions g ON g.session_id = w.id
        ORDER BY w.performed_at DESC, w.id DESC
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


def known_exercises(conn):
    """Exercise names already logged, most used first."""
    return [row[0] for row in conn.execute(
        "SELECT trim(exercise) FROM workout_entries GROUP BY lower(trim(exercise)) ORDER BY COUNT(*) DESC, 1"
    )]


def import_pilot(db_path, pilot_path, workout_ids=None):
    """Copy chosen workouts from the old pilot database. Safe to repeat."""
    with session(pilot_path) as conn:
        workouts = [dict(row) for row in conn.execute("""
            SELECT w.*, g.completed_at, o.source_id, o.content_hash FROM workout_sessions w
            LEFT JOIN gym_workout_completions g ON g.session_id = w.id
            LEFT JOIN gym_offline_imports o ON o.session_id = w.id ORDER BY w.id
        """)]
        if workout_ids is not None:
            missing = set(workout_ids) - {item["id"] for item in workouts}
            if missing:
                raise ValueError(f"Treino não encontrado no piloto: {sorted(missing)}")
            workouts = [item for item in workouts if item["id"] in workout_ids]
        for item in workouts:
            item["entries"] = [dict(row) for row in conn.execute(
                "SELECT * FROM workout_entries WHERE session_id=? ORDER BY id", (item["id"],))]

    copied = skipped = 0
    with session(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        for item in workouts:
            # Treinos vindos do celular mantêm o ID original, para que reimportar o JSON não duplique.
            source_id = item["source_id"] or str(uuid5(NAMESPACE_URL, f"pilot:{item['id']}:{item['created_at']}"))
            if conn.execute("SELECT 1 FROM gym_offline_imports WHERE source_id=?", (source_id,)).fetchone():
                skipped += 1
                continue
            new_id = create_workout(conn, item["session_name"], performed_at=item["performed_at"],
                                    duration_min=item["duration_min"], rpe=item["rpe"], notes=item["notes"])
            for entry in item["entries"]:
                add_workout_entry(conn, new_id, entry["exercise"], entry["sets"], entry["reps"],
                                  load_kg=entry["load_kg"], rir=entry["rir"],
                                  substitution_for=entry["substitution_for"], notes=entry["notes"])
            if item["completed_at"]:
                conn.execute("INSERT INTO gym_workout_completions VALUES (?, ?)", (new_id, item["completed_at"]))
            digest = item["content_hash"] or hashlib.sha256(
                json.dumps(item["entries"], sort_keys=True).encode()).hexdigest()
            conn.execute("INSERT INTO gym_offline_imports VALUES (?, ?, ?)", (source_id, new_id, digest))
            copied += 1
    return copied, skipped
