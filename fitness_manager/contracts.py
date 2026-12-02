"""Versioned, deterministic contracts for Fitness Manager domain records."""
from __future__ import annotations

import math

WORKOUT_ENTRY_CONTRACT = "fitness.workout-entry.v1"
EXECUTION_EVENT_CONTRACT = "fitness.execution-event.v1"


def validate_workout_entry(exercise, sets, reps, *, load_kg=None, rir=None) -> None:
    if not isinstance(exercise, str) or not exercise.strip() or len(exercise.strip()) > 160:
        raise ValueError("exercise deve ser texto não vazio com até 160 caracteres")
    if isinstance(sets, bool) or not isinstance(sets, int) or not 1 <= sets <= 20:
        raise ValueError("sets deve ser inteiro entre 1 e 20")
    if isinstance(reps, bool) or not isinstance(reps, int) or not 1 <= reps <= 100:
        raise ValueError("reps deve ser inteiro entre 1 e 100")
    if load_kg is not None and (isinstance(load_kg, bool) or not isinstance(load_kg, (int, float))
                                or not math.isfinite(load_kg) or not 0 <= load_kg <= 500):
        raise ValueError("load_kg deve estar entre 0 e 500")
    if rir is not None and (isinstance(rir, bool) or not isinstance(rir, (int, float))
                            or not math.isfinite(rir) or not 0 <= rir <= 10):
        raise ValueError("rir deve estar entre 0 e 10")
