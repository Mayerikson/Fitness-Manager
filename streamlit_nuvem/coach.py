"""Fichas, trocas e ajustes do treino. Regras simples e explicáveis, sem IA e sem depender da tela."""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote_plus

sys.path.append(str(Path(__file__).resolve().parents[1]))

from fitness_manager.training_recommendations import suggest_from_history  # noqa: E402

FEELINGS = {1: "Muito cansado", 2: "Cansado", 3: "Normal", 4: "Bem", 5: "Muito bem"}

VIDEOS = {
    "Supino reto com barra": "https://youtu.be/EZMYCLKuGow",
    "Remada curvada com barra, pegada pronada": "https://youtu.be/TfxJMertfsw",
    "Agachamento livre": "https://youtu.be/zgk71dUUt0Y",
}

# Exercícios comuns por padrão de movimento. Mesma linha = alternativa parecida, não idêntica.
GROUPS = {
    "Peito": ["Supino reto com barra", "Supino reto com halteres", "Supino máquina", "Flexão de braço"],
    "Peito inclinado": ["Supino inclinado com halteres", "Supino inclinado com barra", "Supino inclinado máquina"],
    "Peito (abertura)": ["Crucifixo máquina", "Crossover", "Crucifixo com halteres"],
    "Costas (remada)": ["Remada curvada com barra, pegada pronada", "Remada baixa", "Remada máquina", "Remada unilateral com halter"],
    "Costas (puxada)": ["Puxada na frente", "Puxada com triângulo", "Barra fixa assistida"],
    "Ombros": ["Desenvolvimento com halteres", "Desenvolvimento máquina", "Desenvolvimento com barra"],
    "Ombros (lateral)": ["Elevação lateral com halteres", "Elevação lateral na polia"],
    "Bíceps": ["Rosca direta", "Rosca alternada", "Rosca martelo", "Rosca na polia"],
    "Tríceps": ["Tríceps na polia", "Tríceps francês", "Tríceps máquina"],
    "Pernas (joelho)": ["Agachamento livre", "Leg press", "Agachamento no hack", "Agachamento com halter"],
    "Quadríceps": ["Cadeira extensora", "Avanço com halteres"],
    "Posterior e glúteo": ["Levantamento terra romeno", "Elevação pélvica", "Stiff com halteres"],
    "Posterior": ["Cadeira flexora", "Mesa flexora"],
    "Panturrilha": ["Panturrilha em pé", "Panturrilha no leg press", "Panturrilha sentado"],
    "Abdômen": ["Abdominal na polia", "Abdominal no solo", "Abdominal máquina"],
}
CATALOG = [name for names in GROUPS.values() for name in names]


def _plan(**days) -> list[dict]:
    return [{"day": day, "exercise": exercise, "sets": sets, "reps": reps}
            for day, rows in days.items() for exercise, sets, reps in rows]


TEMPLATES = {
    "Corpo inteiro · 3 dias": _plan(
        A=[("Agachamento livre", 3, "8-12"), ("Supino reto com barra", 3, "8-12"),
           ("Remada curvada com barra, pegada pronada", 3, "8-12"), ("Elevação lateral com halteres", 2, "10-15"),
           ("Abdominal no solo", 2, "10-15")],
        B=[("Levantamento terra romeno", 3, "8-12"), ("Desenvolvimento com halteres", 3, "8-12"),
           ("Puxada na frente", 3, "8-12"), ("Cadeira extensora", 2, "10-15"), ("Panturrilha em pé", 2, "10-15")],
        C=[("Leg press", 3, "8-12"), ("Supino inclinado com halteres", 3, "8-12"), ("Remada baixa", 3, "8-12"),
           ("Cadeira flexora", 2, "10-15"), ("Rosca direta", 2, "10-15"), ("Tríceps na polia", 2, "10-15")]),
    "ABC por grupos · 3 a 6 dias": _plan(
        A=[("Supino reto com barra", 3, "8-12"), ("Supino inclinado com halteres", 3, "8-12"),
           ("Desenvolvimento com halteres", 3, "8-12"), ("Elevação lateral com halteres", 3, "10-15"),
           ("Tríceps na polia", 3, "10-15")],
        B=[("Puxada na frente", 3, "8-12"), ("Remada baixa", 3, "8-12"),
           ("Remada unilateral com halter", 2, "8-12"), ("Rosca direta", 3, "10-15"), ("Rosca martelo", 2, "10-15")],
        C=[("Agachamento livre", 3, "8-12"), ("Leg press", 3, "8-12"), ("Levantamento terra romeno", 3, "8-12"),
           ("Cadeira flexora", 2, "10-15"), ("Panturrilha em pé", 3, "10-15"), ("Abdominal na polia", 2, "10-15")]),
    "Superior e inferior · 4 dias": _plan(
        **{"Superior 1": [("Supino reto com barra", 3, "6-10"), ("Remada curvada com barra, pegada pronada", 3, "6-10"),
                          ("Desenvolvimento com halteres", 2, "8-12"), ("Puxada na frente", 2, "8-12"),
                          ("Tríceps na polia", 2, "10-15")],
           "Inferior 1": [("Agachamento livre", 3, "6-10"), ("Levantamento terra romeno", 3, "8-12"),
                          ("Cadeira extensora", 2, "10-15"), ("Panturrilha em pé", 3, "10-15")],
           "Superior 2": [("Supino inclinado com halteres", 3, "8-12"), ("Remada baixa", 3, "8-12"),
                          ("Elevação lateral com halteres", 3, "10-15"), ("Rosca direta", 2, "10-15")],
           "Inferior 2": [("Leg press", 3, "8-12"), ("Elevação pélvica", 3, "8-12"),
                          ("Cadeira flexora", 3, "10-15"), ("Abdominal na polia", 2, "10-15")]}),
}


def video(exercise: str) -> tuple[str, bool]:
    """Link e se ele é um vídeo já escolhido (True) ou só uma busca (False)."""
    if exercise in VIDEOS:
        return VIDEOS[exercise], True
    return f"https://www.youtube.com/results?search_query={quote_plus('como fazer ' + exercise + ' execução')}", False


def alternatives(exercise: str) -> list[str]:
    return next(([name for name in names if name != exercise] for names in GROUPS.values() if exercise in names), [])


def days(items: list[dict]) -> list[str]:
    return list(dict.fromkeys(item["day"] for item in items))


def next_day(items: list[dict], workouts: list[dict], today: date) -> str:
    """Continua o dia de hoje ou sugere o seguinte ao último treinado."""
    order = days(items)
    for workout in workouts:
        if workout.get("plan_day") in order:
            if workout["date"] == today.isoformat():
                return workout["plan_day"]
            return order[(order.index(workout["plan_day"]) + 1) % len(order)]
    return order[0]


def valid_reps(text: str) -> bool:
    low, dash, high = str(text).partition("-")
    return low.isdigit() and 1 <= int(low) <= 300 and (not dash or (high.isdigit() and int(low) <= int(high) <= 300))


def clean_plan(rows: list[dict]) -> list[dict]:
    """Confere a ficha editada na tela. Levanta ValueError com a linha a corrigir."""
    items = []
    for number, row in enumerate(rows, 1):
        day, exercise = str(row.get("Dia") or "").strip(), str(row.get("Exercício") or "").strip()
        reps = str(row.get("Repetições") or "").strip().replace(" ", "").replace("–", "-")
        if not any((day, exercise, reps)):
            continue
        if not 1 <= len(day) <= 40 or not 1 <= len(exercise) <= 100:
            raise ValueError(f"Linha {number}: preencha o dia e o exercício.")
        try:
            sets = int(row.get("Séries"))
        except (TypeError, ValueError):
            sets = 0
        if not 1 <= sets <= 20:
            raise ValueError(f"Linha {number}: use de 1 a 20 séries.")
        if not valid_reps(reps):
            raise ValueError(f"Linha {number}: escreva as repetições como 10 ou 8-12.")
        items.append({"day": day, "exercise": exercise, "sets": sets, "reps": reps})
    if not items:
        raise ValueError("A ficha precisa de pelo menos um exercício.")
    if len(items) > 100:
        raise ValueError("A ficha aceita até 100 linhas.")
    return items


def _history(workouts: list[dict], exercise: str, today: date) -> list[dict]:
    rows = []
    sessions = [w for w in workouts if w["date"] < today.isoformat()
                and any(e["exercise"] == exercise for e in w["entries"])][:6]
    for workout in sessions:
        rows += [{"session_id": workout["id"], "performed_at": workout["date"], "reps": entry["reps"],
                  "load_kg": entry["loadKg"], "rir": entry.get("rir")}
                 for entry in reversed(workout["entries"]) if entry["exercise"] == exercise]
    return rows


def advise(workouts: list[dict], item: dict, checkin: dict | None, today: date) -> dict:
    """O que fazer hoje neste exercício, considerando o histórico e como a pessoa está."""
    history = _history(workouts, item["exercise"], today)
    load = history[0]["load_kg"] if history else None
    kilos = f"{load:g} kg".replace(".", ",") if load is not None else ""
    base = {"sets": item["sets"], "reps": item["reps"], "load": load}
    if checkin and checkin.get("pain"):
        return base | {"title": "Sem aumento de carga hoje",
                       "text": "Você marcou dor. Pule o que incomodar, não force e procure um profissional se continuar."}
    result = suggest_from_history(
        history, exercise=item["exercise"], training_status="regular", today=today,
        ranges={"sets": str(item["sets"]), "reps": item["reps"]})
    if result["status"] == "NEEDS_BASELINE":
        return base | {"sets": min(item["sets"], 2), "title": "Descubra sua carga",
                       "text": "Primeira vez neste exercício. Aqueça e escolha um peso leve, que deixe 4 a 5 repetições em reserva."}
    if result["status"] == "CONSERVATIVE_RETURN":
        return base | {"sets": min(item["sets"], 2), "load": None, "title": "Volte com calma",
                       "text": f"Faz {result['days_off']} dias que você não faz este exercício. Use bem menos que {kilos} e deixe "
                               "4 ou mais repetições em reserva."}
    if checkin and (checkin["feeling"] <= 2 or (checkin.get("sleep_hours") is not None and checkin["sleep_hours"] < 5)):
        return base | {"sets": max(1, item["sets"] - 1), "title": "Dia mais leve",
                       "text": f"Você está cansado ou dormiu pouco. Faça uma série a menos, com até {kilos}, "
                               "deixando 3 a 4 repetições em reserva."}
    if result["status"] == "PROGRESSION_CANDIDATE":
        return base | {"title": "Pode subir um pouco",
                       "text": f"Seus dois últimos treinos com {kilos} sobraram. Teste o menor aumento disponível. "
                               "Se a técnica piorar, volte."}
    return base | {"title": "Mantenha a carga",
                   "text": f"Continue com {kilos} até fazer {item['reps'].split('-')[-1]} repetições em todas as séries, "
                           "com 3 ou mais em reserva, em dois treinos seguidos."}


def review(workouts: list[dict], checkins: list[dict], items: list[dict], today: date) -> list[tuple[str, str]]:
    """Leitura das últimas semanas, com sugestões que a pessoa decide se segue."""
    notes = []
    week = (today - timedelta(days=6)).isoformat()
    recent = [c for c in checkins if c["date"] >= week]
    if any(c.get("pain") for c in recent):
        notes.append(("Dor nesta semana", "Troque ou retire o exercício que incomoda e procure um profissional se a dor continuar."))
    if sum(c["feeling"] <= 2 for c in recent) >= 3:
        notes.append(("Cansaço acumulado", "Você marcou cansaço em 3 ou mais dias. Faça uma semana leve: metade das séries e a mesma "
                                           "carga ou menos."))
    trained = len({w["date"] for w in workouts if w["date"] > (today - timedelta(days=14)).isoformat()})
    planned = len(days(items)) if items else 0
    if planned and workouts and trained < planned:
        notes.append(("Poucos treinos", f"Foram {trained} em 14 dias, e sua ficha tem {planned} dias. Uma ficha de corpo inteiro "
                                        "aproveita melhor os dias em que você consegue ir."))
    for exercise in dict.fromkeys(item["exercise"] for item in items):
        best = []
        for workout in workouts:
            sets = [(e["loadKg"], e["reps"]) for e in workout["entries"] if e["exercise"] == exercise]
            if sets:
                best.append(max(sets))
        if len(best) >= 5 and max(best[:3]) <= max(best[3:6]):
            options = alternatives(exercise)
            swap = f" ou troque por {options[0]} por algumas semanas" if options else ""
            notes.append((f"{exercise} parou de evoluir", "Sem melhora nos últimos 3 treinos. Confira sono e técnica, reduza "
                                                          f"cerca de 10% da carga e suba de novo{swap}."))
    return notes


def ai_summary(workouts: list[dict], checkins: list[dict], plan: dict | None, today: date) -> str:
    """Texto pronto para colar em uma IA, com as últimas quatro semanas."""
    since = (today - timedelta(days=28)).isoformat()
    data = {
        "ficha": {"nome": plan["name"], "itens": plan["items"]} if plan else None,
        "treinos": [{"data": w["date"], "dia": w.get("plan_day"), "series": w["entries"]}
                    for w in workouts if w["date"] >= since],
        "como_me_senti": [c for c in checkins if c["date"] >= since],
    }
    return ("Analise meu treino das últimas 4 semanas e sugira ajustes na ficha.\n"
            "Explique o motivo de cada mudança e aponte o que os dados não permitem concluir. Não invente cargas. "
            "Se houver dor registrada, não sugira aumento e recomende avaliação profissional.\n"
            "Responda com a ficha ajustada em tabela: Dia, Exercício, Séries, Repetições.\n"
            "Escalas: feeling vai de 1 (muito cansado) a 5 (muito bem); rir é quantas repetições sobraram.\n\n"
            + json.dumps(data, ensure_ascii=False, separators=(",", ":")))
