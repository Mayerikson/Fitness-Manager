"""Import finished workouts exported by the offline gym app."""

from datetime import date, datetime
import hashlib
import json
from uuid import UUID

from .db import session
from .workouts import add_workout_entry, create_workout

MAX_FILE_BYTES = 2 * 1024 * 1024


def parse_workouts(raw):
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError("O arquivo deve ter até 2 MB.")
    try:
        document = json.loads(raw)
        if document["format"] != "fitness-manager-academia" or type(document["version"]) is not int or document["version"] != 1:
            raise ValueError
        workouts = document["workouts"]
        if not isinstance(workouts, list) or not 1 <= len(workouts) <= 500:
            raise ValueError
        return [_parse_workout(item) for item in workouts]
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise ValueError("Arquivo inválido. Exporte os treinos concluídos pelo Modo Academia Offline.") from exc


def _parse_workout(item):
    source_id = str(UUID(item["id"]))
    performed_at = date.fromisoformat(item["date"]).isoformat()
    completed_at = item["completedAt"]
    completion = datetime.strptime(completed_at, "%Y-%m-%dT%H:%M:%S.%fZ")
    completed_at = completion.isoformat(timespec="milliseconds") + "Z"
    entries = item["entries"]
    if not isinstance(entries, list) or not 1 <= len(entries) <= 500:
        raise ValueError
    parsed = []
    for entry in entries:
        exercise = entry["exercise"].strip()
        reps = entry["reps"]
        load = entry["loadKg"]
        if not 1 <= len(exercise) <= 100 or not exercise.isprintable():
            raise ValueError
        if type(reps) is not int or not 1 <= reps <= 999:
            raise ValueError
        if type(load) not in (int, float) or not 0 <= load <= 9999:
            raise ValueError
        parsed.append((exercise, reps, float(load) or 0.0))
    return source_id, performed_at, completed_at, parsed


def import_workouts(db_path, raw):
    workouts = parse_workouts(raw)
    imported, duplicates = [], 0
    with session(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS gym_offline_imports (
                source_id TEXT PRIMARY KEY,
                session_id INTEGER NOT NULL UNIQUE REFERENCES workout_sessions(id),
                content_hash TEXT NOT NULL
            )
        """)
        for source_id, performed_at, completed_at, entries in workouts:
            canonical = json.dumps((performed_at, completed_at, entries), ensure_ascii=True)
            digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            existing = conn.execute(
                "SELECT content_hash FROM gym_offline_imports WHERE source_id=?", (source_id,)
            ).fetchone()
            if existing:
                if existing["content_hash"] != digest:
                    raise ValueError("Um treino do arquivo já foi importado com dados diferentes.")
                duplicates += 1
                continue
            workout_id = create_workout(conn, "Treino offline", performed_at=performed_at)
            for exercise, reps, load in entries:
                add_workout_entry(conn, workout_id, exercise, 1, reps, load_kg=load)
            conn.execute(
                "INSERT INTO gym_workout_completions(session_id, completed_at) VALUES (?, ?)",
                (workout_id, completed_at),
            )
            conn.execute(
                "INSERT INTO gym_offline_imports VALUES (?, ?, ?)", (source_id, workout_id, digest)
            )
            imported.append(workout_id)
    return imported, duplicates
