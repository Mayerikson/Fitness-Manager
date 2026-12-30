"""Import finished workouts exported by the offline gym app."""

from datetime import date, datetime
import hashlib
import json
from typing import NamedTuple
from uuid import UUID

from .contracts import validate_workout_entry
from .db import session
from .workouts import add_workout_entry, create_workout

MAX_FILE_BYTES = 2 * 1024 * 1024
SUPPORTED_VERSIONS = (1, 2)  # v2 acrescenta "rir" opcional em cada série


class ImportResult(NamedTuple):
    imported: list
    duplicates: int
    rejected: list  # uma mensagem por treino recusado


def parse_workouts(raw):
    """Validate the envelope. Each workout is validated separately on import."""
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError("O arquivo deve ter até 2 MB.")
    try:
        document = json.loads(raw)
        if document["format"] != "fitness-manager-academia" or type(document["version"]) is not int:
            raise ValueError
        version = document["version"]
        workouts = document["workouts"]
        if not isinstance(workouts, list) or not 1 <= len(workouts) <= 500:
            raise ValueError
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise ValueError("Arquivo inválido. Exporte os treinos concluídos pelo Modo Academia Offline.") from exc
    if version not in SUPPORTED_VERSIONS:
        raise ValueError("Este arquivo veio de uma versão mais nova do app. Atualize o Fitness Manager no PC.")
    return workouts


def _parse_workout(item):
    try:
        source_id = str(UUID(item["id"]))
        performed_at = date.fromisoformat(item["date"]).isoformat()
        completion = datetime.strptime(item["completedAt"], "%Y-%m-%dT%H:%M:%S.%fZ")
        completed_at = completion.isoformat(timespec="milliseconds") + "Z"
        entries = [(entry["exercise"].strip(), entry["reps"], entry["loadKg"], entry.get("rir"))
                   for entry in item["entries"]]
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError("dados incompletos ou em formato inválido") from exc
    if not 1 <= len(entries) <= 500:
        raise ValueError("o treino deve ter entre 1 e 500 séries")
    parsed = []
    for number, (exercise, reps, load, rir) in enumerate(entries, 1):
        try:
            if not exercise.isprintable():
                raise ValueError("nome de exercício com caracteres inválidos")
            if load is None:
                raise ValueError("carga ausente")
            validate_workout_entry(exercise, 1, reps, load_kg=load, rir=rir)
        except ValueError as exc:
            raise ValueError(f"série {number}: {exc}") from exc
        # Sem RIR a tupla é igual à da v1, então reexportar um treino antigo mantém o mesmo hash.
        entry = (exercise, reps, float(load) or 0.0)
        parsed.append(entry if rir is None else (*entry, float(rir)))
    return source_id, performed_at, completed_at, parsed


def _label(position, item):
    day = item.get("date") if isinstance(item, dict) else None
    return f"Treino {position}" + (f" ({day[:10]})" if isinstance(day, str) and day[:10].isprintable() else "")


def import_workouts(db_path, raw):
    """Import valid workouts in one transaction and report the ones left out."""
    imported, duplicates, rejected = [], 0, []
    workouts = parse_workouts(raw)
    with session(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        for position, item in enumerate(workouts, 1):
            try:
                source_id, performed_at, completed_at, entries = _parse_workout(item)
            except ValueError as exc:
                rejected.append(f"{_label(position, item)}: {exc}.")
                continue
            canonical = json.dumps((performed_at, completed_at, entries), ensure_ascii=True)
            digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            existing = conn.execute(
                "SELECT content_hash FROM gym_offline_imports WHERE source_id=?", (source_id,)
            ).fetchone()
            if existing:
                if existing["content_hash"] == digest:
                    duplicates += 1
                else:
                    rejected.append(f"{_label(position, item)}: já foi importado com dados diferentes; "
                                    "a versão gravada no PC foi mantida.")
                continue
            workout_id = create_workout(conn, "Treino offline", performed_at=performed_at)
            for exercise, reps, load, *rir in entries:
                add_workout_entry(conn, workout_id, exercise, 1, reps, load_kg=load, rir=rir[0] if rir else None)
            conn.execute(
                "INSERT INTO gym_workout_completions(session_id, completed_at) VALUES (?, ?)",
                (workout_id, completed_at),
            )
            conn.execute(
                "INSERT INTO gym_offline_imports VALUES (?, ?, ?)", (source_id, workout_id, digest)
            )
            imported.append(workout_id)
    return ImportResult(imported, duplicates, rejected)
