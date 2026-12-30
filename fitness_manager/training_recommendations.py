"""Conservative, history-aware training suggestions.

Suggestions are proposals, not diagnoses or automatic prescriptions. They use
recorded exercise history and explicit user context; they never infer a working
load from height, sex or body weight.
"""
from __future__ import annotations

import json
from datetime import date, timedelta


GOAL_RANGES = {
    "general": {"sets": "2", "reps": "8-12"},
    "hypertrophy": {"sets": "2-3", "reps": "8-12"},
    "strength": {"sets": "2-3", "reps": "5-8"},
    "endurance": {"sets": "2", "reps": "12-15"},
}


HISTORY_SESSIONS = 6


def _history(conn, exercise: str) -> list[dict]:
    rows = conn.execute(
        """SELECT s.id AS session_id, s.performed_at, s.rpe AS session_rpe, e.sets, e.reps, e.load_kg, e.rir
           FROM workout_entries e JOIN workout_sessions s ON s.id=e.session_id
           WHERE lower(trim(e.exercise))=lower(trim(?1)) AND s.id IN (
               SELECT DISTINCT s2.id FROM workout_entries e2 JOIN workout_sessions s2 ON s2.id=e2.session_id
               WHERE lower(trim(e2.exercise))=lower(trim(?1))
               ORDER BY s2.performed_at DESC, s2.id DESC LIMIT ?2)
           ORDER BY s.performed_at DESC, s.id DESC, e.id DESC""",
        (exercise, HISTORY_SESSIONS),
    ).fetchall()
    return [dict(row) for row in rows]


def suggest_training(conn, *, exercise: str, training_status: str, goal: str = "general",
                     days_off: int | None = None, pain_or_symptoms: bool = False,
                     today: date | None = None) -> dict:
    if not exercise.strip():
        raise ValueError("exercise obrigatório")
    if training_status not in {"new", "returning", "regular"}:
        raise ValueError("training_status deve ser new, returning ou regular")
    if goal not in GOAL_RANGES:
        raise ValueError("goal inválido")
    if days_off is not None and (isinstance(days_off, bool) or days_off < 0 or days_off > 3650):
        raise ValueError("days_off deve estar entre 0 e 3650")
    if pain_or_symptoms:
        return {
            "status": "BLOCKED", "exercise": exercise,
            "reason": "dor ou sintoma informado; não gerar progressão/carga. Procure avaliação profissional apropriada.",
            "plan": None, "requires_human_review": True,
        }

    return suggest_from_history(_history(conn, exercise), exercise=exercise, training_status=training_status,
                                goal=goal, days_off=days_off, today=today)


def suggest_from_history(history: list[dict], *, exercise: str, training_status: str, goal: str = "general",
                         days_off: int | None = None, today: date | None = None, ranges: dict | None = None) -> dict:
    """Apply the rules to records already loaded, newest first, from any storage."""
    last_date = None
    if history:
        try:
            last_date = date.fromisoformat(history[0]["performed_at"])
        except (TypeError, ValueError):
            last_date = None
    computed_days = ((today or date.today()) - last_date).days if last_date else None
    gap = days_off if days_off is not None else computed_days
    ranges = ranges or GOAL_RANGES[goal]

    if training_status == "returning" or (training_status == "regular" and gap is not None and gap >= 28):
        plan = {
            "sets": "1-2", "reps": "8-12", "intensity": "RIR >=4 / esforço leve a moderado",
            "load_kg": None,
            "load_selection": "Não reutilize automaticamente a carga antiga. Faça aquecimento gradual e escolha carga claramente confortável.",
            "progression": "Manter ou reduzir estímulo inicial; reavaliar técnica, tolerância e recuperação antes de progredir.",
            "review_after_days": 28,
        }
        rationale = f"Retorno após intervalo de {gap if gap is not None else 'duração não informada'} dia(s); volume e esforço iniciais reduzidos."
        status = "CONSERVATIVE_RETURN"
    elif training_status == "new" or not history:
        plan = {
            "sets": "1-2", "reps": "8-12", "intensity": "RIR 4-5 / RPE aproximado 5-6",
            "load_kg": None,
            "load_selection": "Comece com aquecimento progressivo e escolha carga leve que permita técnica estável e várias repetições em reserva.",
            "progression": "Estabeleça uma linha de base em sessões supervisionadas; não aumentar carga automaticamente.",
            "review_after_days": 28,
        }
        rationale = "Sem histórico suficiente para estimar carga com segurança; iniciar com volume baixo e estabelecer referência."
        status = "NEEDS_BASELINE"
    else:
        # A progression gate requires two distinct recent sessions, both with
        # recorded RIR >= 3 and the top of the goal's rep range. Missing RIR is not treated as success.
        sessions = []
        for row in history:
            if not sessions or sessions[-1]["session_id"] != row["session_id"]:
                sessions.append({"session_id": row["session_id"], "performed_at": row["performed_at"], "entries": []})
            sessions[-1]["entries"].append(row)
        recent_two = sessions[:2]
        target_top_reps = int(ranges["reps"].split("-")[-1])
        progression_ready = (
            len(recent_two) == 2
            and all(all((e["rir"] is not None and float(e["rir"]) >= 3 and int(e["reps"]) >= target_top_reps)
                        for e in sess["entries"]) for sess in recent_two)
            and len({e["load_kg"] for sess in recent_two for e in sess["entries"]}) == 1
            and next(iter({e["load_kg"] for sess in recent_two for e in sess["entries"]}), None) is not None
        )
        last_load = history[0]["load_kg"]
        if progression_ready:
            load_text = "Considere apenas o menor incremento disponível no equipamento; confirme a técnica e o esforço na sessão."
            progression = "Pode testar o menor incremento; se a técnica ou o RIR piorarem, retorne à carga anterior."
            status = "PROGRESSION_CANDIDATE"
        else:
            load_text = "Manter a última carga registrada; se não houver carga registrada, estabelecer baseline."
            progression = "Manter carga e consolidar a faixa de repetições. RIR ausente ou histórico insuficiente não autoriza progressão."
            status = "MAINTAIN_AND_OBSERVE"
        plan = {
            "sets": ranges["sets"], "reps": ranges["reps"], "intensity": "RIR 2-4, sem falha forçada",
            "load_kg": last_load, "load_selection": load_text, "progression": progression,
            "review_after_days": 28,
        }
        rationale = "Sugestão baseada nos registros recentes do mesmo exercício e em uma regra conservadora de progressão."
    return {
        "status": status, "exercise": exercise, "goal": goal, "training_status": training_status,
        "days_off": gap, "history_sessions": len({x["session_id"] for x in history}),
        "last_recorded_load_kg": history[0]["load_kg"] if history else None,
        "plan": plan, "rationale": rationale, "requires_human_review": True,
        "disclaimer": "Sugestão geral baseada nos registros disponíveis; não substitui avaliação profissional. Altura, sexo e peso corporal não determinam a carga de um exercício.",
    }


def save_suggestion(conn, suggestion: dict) -> int | None:
    if suggestion.get("status") == "BLOCKED" or not suggestion.get("plan"):
        return None
    proposed = json.dumps(suggestion["plan"], ensure_ascii=False, sort_keys=True)
    evidence = json.dumps({
        "exercise": suggestion["exercise"],
        "history_sessions": suggestion.get("history_sessions", 0),
        "days_off": suggestion.get("days_off"),
        "last_recorded_load_kg": suggestion.get("last_recorded_load_kg"),
        "status": suggestion["status"],
    }, ensure_ascii=False, sort_keys=True)
    review_date = (date.today() + timedelta(days=int(suggestion["plan"]["review_after_days"]))).isoformat()
    cursor = conn.execute(
        """INSERT INTO plan_decisions
           (decided_at,domain,current_plan,proposed_plan,evidence,rationale,uncertainty,approval_status,review_date)
           VALUES(?,?,?,?,?,?,?,?,?)""",
        (date.today().isoformat(), "training", None, proposed, evidence,
         suggestion["rationale"], "Carga final depende de técnica, esforço percebido, recuperação e validação humana.",
         "proposed", review_date),
    )
    return int(cursor.lastrowid)
