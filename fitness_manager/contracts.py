"""Versioned, deterministic contracts for Fitness Manager domain records."""
from __future__ import annotations

import math

WORKOUT_ENTRY_CONTRACT = "fitness.workout-entry.v1"
EXECUTION_EVENT_CONTRACT = "fitness.execution-event.v1"

# Limites únicos do projeto. O app offline (academia_offline/core.js) repete os de
# repetições, carga e RIR; tests/test_offline_app.py falha se os valores divergirem.
MAX_EXERCISE_CHARS = 160
MAX_SETS = 30
MAX_REPS = 300
MAX_LOAD_KG = 1000
MAX_RIR = 10
MAX_RUN_KM = 200


def validate_workout_entry(exercise, sets, reps, *, load_kg=None, rir=None) -> None:
    if not isinstance(exercise, str) or not exercise.strip() or len(exercise.strip()) > MAX_EXERCISE_CHARS:
        raise ValueError(f"exercise deve ser texto não vazio com até {MAX_EXERCISE_CHARS} caracteres")
    if isinstance(sets, bool) or not isinstance(sets, int) or not 1 <= sets <= MAX_SETS:
        raise ValueError(f"sets deve ser inteiro entre 1 e {MAX_SETS}")
    if isinstance(reps, bool) or not isinstance(reps, int) or not 1 <= reps <= MAX_REPS:
        raise ValueError(f"reps deve ser inteiro entre 1 e {MAX_REPS}")
    if load_kg is not None and (isinstance(load_kg, bool) or not isinstance(load_kg, (int, float))
                                or not math.isfinite(load_kg) or not 0 <= load_kg <= MAX_LOAD_KG):
        raise ValueError(f"load_kg deve estar entre 0 e {MAX_LOAD_KG}")
    if rir is not None and (isinstance(rir, bool) or not isinstance(rir, (int, float))
                            or not math.isfinite(rir) or not 0 <= rir <= MAX_RIR):
        raise ValueError(f"rir deve estar entre 0 e {MAX_RIR}")
