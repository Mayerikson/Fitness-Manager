"""Quando procurar um especialista. O app não avalia ninguém: ele conta o que a pessoa registrou e diz a quem perguntar.

Os limites são gerais e cautelosos. Um profissional de saúde ainda precisa revisar.
"""
from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from coach import _stalled, _underweight, change_between, exercises_in

DOCTOR = "Médico"
PHYSIO = "Médico ou fisioterapeuta"
FOOD = "Nutricionista"
TRAINER = "Profissional de educação física"

ROLE = ("**O Anilha organiza seu treino e seus registros. Ele não é médico, nutricionista nem personal**, e ninguém acompanha você por aqui. "
        "Para examinar, tratar ou montar algo só para você, procure um especialista.")

SAFETY = """
**🛑 Pare e ligue 192 (SAMU)**
- Dor ou aperto no peito, falta de ar fora do normal, desmaio ou tontura forte.
- Fraqueza de um lado do corpo, confusão ou dificuldade para falar.

**🚑 Pare e procure atendimento no mesmo dia**
- Estalo com inchaço, junta fora do lugar ou não conseguir apoiar o peso.
- Formigamento ou perda de força que não passa.
- Dor muscular muito forte com urina escura.

**📅 Marque uma consulta**
- Dor que não melhora depois de uma semana de descanso, ou que sempre volta no mesmo lugar.
- Cansaço ou sono ruim por semanas.
- Peso mudando sem você querer.
- Comida ou corpo virando motivo de sofrimento.
"""

WHO = """
- **Médico:** dor, doença, remédio, exames e liberação para treinar.
- **Fisioterapeuta:** dor em junta ou músculo e volta de uma lesão.
- **Nutricionista:** o que e quanto comer, e suplementos.
- **Profissional de educação física:** postura, carga e treino feito para você. Confira se ele tem registro no CREF.
- **Psicólogo:** ansiedade, tristeza ou uma relação difícil com a comida ou com o corpo.

O SUS atende de graça: comece pela **UBS** (posto de saúde) mais perto de você.
"""


def _day(text: str) -> str:
    return f"{text[8:10]}/{text[5:7]}"


def _kg(value: float) -> str:
    return f"{value:g} kg".replace(".", ",")


def open_alert(checkins: list[dict], events: list[dict]) -> dict | None:
    """O último sinal grave marcado, se a pessoa ainda não disse que foi avaliada depois dele."""
    last = max((c for c in checkins if c.get("alert")), key=lambda c: c["date"], default=None)
    if not last or any(e["kind"] == "medical_ok" and e["created_at"][:10] >= last["date"] for e in events):
        return None
    return last


def pain_days(checkins: list[dict], today: date, days: int = 28) -> list[dict]:
    """Em quantos dias cada região foi marcada com dor."""
    since = (today - timedelta(days=days - 1)).isoformat()
    count = Counter(area for c in checkins if c["date"] >= since for area in c.get("pain_areas") or [])
    return [{"Região": area, "Dias": total} for area, total in count.most_common()]


def referrals(profile: dict | None, checkins: list[dict], workouts: list[dict], events: list[dict], today: date) -> list[dict]:
    """Quem procurar e por quê, do mais urgente ao menos. Cada motivo cita o que a própria pessoa registrou."""
    profile, found = profile or {}, []

    def add(level, who, title, why):
        found.append({"level": level, "who": who, "title": title, "why": why})

    alert = open_alert(checkins, events)
    if alert:
        add("now", DOCTOR, "Você marcou um sinal grave",
            f"Em {_day(alert['date'])} você marcou dor no peito, falta de ar, desmaio ou tontura forte. Não volte a treinar antes de ser avaliado.")
    if profile.get("limitation") and not any(e["kind"] == "medical_ok" for e in events):
        add("now", DOCTOR, "Você informou uma doença, lesão ou restrição", "Só um médico pode dizer se você pode treinar e com quais cuidados.")

    since = (today - timedelta(days=20)).isoformat()
    recent = [c for c in checkins if c["date"] >= since]
    areas: dict[str, list[str]] = {}
    for c in recent:
        for area in (c.get("pain_areas") or []) or (["Outro lugar"] if c.get("pain") and not c.get("alert") else []):
            areas.setdefault(area, []).append(c["date"])
    for area, when in areas.items():
        if len(when) >= 3 and (date.fromisoformat(max(when)) - date.fromisoformat(min(when))).days >= 7:
            add("soon", PHYSIO, "Uma dor está voltando",
                f"Você marcou dor ({area.lower()}) em {len(when)} dias das últimas 3 semanas. Dor que não passa precisa ser examinada.")

    month = (today - timedelta(days=30)).isoformat()
    weights = sorted((c["date"], float(c["weight_kg"])) for c in checkins if c.get("weight_kg") is not None and c["date"] >= month)
    if len(weights) >= 2 and weights[0][1] - weights[-1][1] >= weights[0][1] * 0.05:
        add("soon", "Médico e nutricionista", "Seu peso caiu rápido",
            "Pelos seus registros, o peso caiu mais de 5% em um mês. Mesmo quando a ideia é emagrecer, vale conferir com um profissional.")
    elif _underweight(profile, checkins):
        add("soon", "Médico ou nutricionista", "Seu peso está abaixo do esperado para a altura", "Converse antes de mudar o treino ou a alimentação.")

    fortnight = [c for c in checkins if c["date"] >= (today - timedelta(days=13)).isoformat()]
    tired = sum(c["feeling"] <= 2 for c in fortnight)
    short = [c for c in fortnight if c.get("sleep_hours") is not None and float(c["sleep_hours"]) < 6]
    if tired >= 5 or len(short) >= 5:
        what = f"cansaço em {tired} dias" if tired >= 5 else f"menos de 6 horas de sono em {len(short)} dias"
        add("soon", DOCTOR, "Seu corpo está pedindo atenção", f"Você marcou {what} das últimas 2 semanas. Pode ter várias causas, e o médico ajuda a achar.")

    waist = change_between(checkins, "waist_cm", today)
    if waist is not None and waist >= 3 or profile.get("diet") == "bad":
        why = f"Sua cintura aumentou {waist:g} cm nos últimos meses.".replace(".", ",", 1) if waist is not None and waist >= 3 else \
            "Você disse que sua alimentação está ruim."
        add("good", FOOD, "A alimentação pode ser o próximo passo", f"{why} O nutricionista monta um plano para a sua rotina, coisa que o app não faz.")

    stuck = [name for name in exercises_in(workouts) if _stalled(workouts, name)]
    if len(stuck) >= 2:
        add("good", TRAINER, "Alguns exercícios pararam de evoluir",
            f"{', '.join(stuck[:3])}. Um profissional pode olhar sua execução e montar um treino para você.")
    elif len(workouts) < 10:
        add("good", TRAINER, "Peça para alguém conferir sua postura",
            "Você está nos primeiros treinos. Mostre sua ficha a um profissional da academia e peça para ele olhar como você faz.")
    order = {"now": 0, "soon": 1, "good": 2}
    return sorted(found, key=lambda item: order[item["level"]])


def visit_summary(profile: dict | None, checkins: list[dict], workouts: list[dict], today: date) -> str:
    """Resumo simples para mostrar na consulta. Só o que a pessoa registrou, sem opinião do app."""
    since = (today - timedelta(days=27)).isoformat()
    recent, done = [c for c in checkins if c["date"] >= since], [w for w in workouts if w["date"] >= since]
    lines = [f"Resumo dos meus registros, de {_day(since)} a {today:%d/%m/%Y}", "Anotado por mim no app Anilha. Não é avaliação nem diagnóstico.", "",
             f"Treinos: {len(done)}"]
    pains = pain_days(checkins, today)
    lines.append("Dias com dor: " + (", ".join(f"{row['Região'].lower()} ({row['Dias']})" for row in pains) if pains else "nenhum marcado"))
    alerts = [_day(c["date"]) for c in recent if c.get("alert")]
    if alerts:
        lines.append(f"Dor no peito, falta de ar, desmaio ou tontura forte: {', '.join(sorted(alerts))}")
    sleep = [float(c["sleep_hours"]) for c in recent if c.get("sleep_hours") is not None]
    if sleep:
        lines.append(f"Sono: média de {sum(sleep) / len(sleep):.1f} horas, em {len(sleep)} dias anotados".replace(".", ",", 1))
    lines.append(f"Dias cansado: {sum(c['feeling'] <= 2 for c in recent)} de {len(recent)} anotados")
    weights = sorted((c["date"], float(c["weight_kg"])) for c in recent if c.get("weight_kg") is not None)
    if weights:
        lines.append("Peso: " + (f"{_kg(weights[0][1])} em {_day(weights[0][0])}, " if len(weights) > 1 else "")
                     + f"{_kg(weights[-1][1])} em {_day(weights[-1][0])}")
    if (profile or {}).get("limitation"):
        lines.append("Informei no app que tenho doença, lesão ou restrição.")
    notes = [f"- {_day(c['date'])}: {c['note']}" for c in sorted(recent, key=lambda c: c["date"]) if c.get("note")]
    return "\n".join([*lines, *(["", "Minhas observações:", *notes] if notes else [])])
