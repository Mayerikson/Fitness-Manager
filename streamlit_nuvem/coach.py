"""Fichas, trocas e ajustes do treino. Regras simples e explicáveis, sem IA e sem depender da tela."""
from __future__ import annotations

import json
import math
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, quote_plus, urlsplit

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
    "Glúteos (lateral)": ["Cadeira abdutora", "Abdução na polia"],
    "Posterior": ["Cadeira flexora", "Mesa flexora"],
    "Panturrilha": ["Panturrilha em pé", "Panturrilha no leg press", "Panturrilha sentado"],
    "Abdômen": ["Abdominal na polia", "Abdominal no solo", "Abdominal máquina"],
}
# Nome equivalente na biblioteca pessoal de vídeos, quando a pessoa tem uma.
VIDEO_NAMES = {
    "Supino reto com barra": "Supino Reto Barra", "Supino reto com halteres": "Supino Reto Halteres",
    "Flexão de braço": "Flexão De Braço", "Supino inclinado com halteres": "Supino Inclinado Halteres",
    "Supino inclinado com barra": "Supino Inclinado Barra", "Crucifixo máquina": "Peck Deck / Crucifixo Na Máquina",
    "Crossover": "Cross-Over Polia Média", "Crucifixo com halteres": "Crucifixo Reto Halteres",
    "Remada curvada com barra, pegada pronada": "Remada Curvada Barra Peg Pronada", "Remada baixa": "Remada Cross Peg Neutra",
    "Remada máquina": "Remada Máquina Peg Neutra", "Remada unilateral com halter": "Remada Halter Unilateral Peg Neutra",
    "Puxada na frente": "Puxada Vertical Peg Pronada", "Puxada com triângulo": "Puxada Vertical Com Triângulo",
    "Desenvolvimento com halteres": "Desenvolvimento Halteres", "Desenvolvimento máquina": "Desenvolvimento Máquina",
    "Desenvolvimento com barra": "Desenvolvimento Militar", "Elevação lateral com halteres": "Elevação Lateral Halteres",
    "Elevação lateral na polia": "Elevação Lateral Cross Anterior", "Rosca direta": "Rosca Direta Barra Reta ou Barra W",
    "Rosca alternada": "Rosca Alternada Halteres", "Rosca martelo": "Rosca Martelo Halteres", "Rosca na polia": "Rosca Direta Cross",
    "Tríceps na polia": "Tríceps Pulley Peg Pronada", "Tríceps francês": "Rosca Francesa Halteres Peg Neutra",
    "Agachamento livre": "Agachamento Livre", "Leg press": "Leg Press", "Agachamento no hack": "Agachamento Hack",
    "Agachamento com halter": "Agachamento Halteres", "Cadeira extensora": "Cadeira Extensora", "Avanço com halteres": "Avanço Halteres",
    "Stiff com halteres": "Stiff Halteres", "Elevação pélvica": "Elevação Pélvica Barra", "Cadeira flexora": "Cadeira Flexora",
    "Mesa flexora": "Mesa Flexora", "Panturrilha em pé": "Gêmeos Em Pé Máquina", "Panturrilha no leg press": "Gêmeos Leg Press",
    "Panturrilha sentado": "Gêmeos Sentado Máquina", "Abdominal no solo": "Supra",
}

# Grupos e músculos que costumam exigir cada região. Usado só para evitar, nunca para diagnosticar.
PAIN_AREAS = {
    "Ombro": {"Peito", "Peito inclinado", "Peito (abertura)", "Ombros", "Ombros (lateral)", "Costas (puxada)",
              "Peitoral", "Deltóides", "Trapézio", "Dorsais"},
    "Cotovelo ou punho": {"Peito", "Peito inclinado", "Costas (remada)", "Costas (puxada)", "Ombros", "Bíceps", "Tríceps",
                          "Peitoral", "Dorsais", "Deltóides", "Antebraço"},
    "Lombar": {"Costas (remada)", "Pernas (joelho)", "Posterior e glúteo", "Abdômen", "Dorsais", "Coxas", "Glúteos", "Abdômen e core"},
    "Quadril": {"Glúteos (lateral)", "Pernas (joelho)", "Quadríceps", "Posterior e glúteo", "Coxas", "Glúteos"},
    "Joelho": {"Pernas (joelho)", "Quadríceps", "Posterior", "Coxas"},
    "Tornozelo ou pé": {"Pernas (joelho)", "Quadríceps", "Panturrilha", "Panturrilhas", "Coxas"},
    "Pescoço": {"Ombros", "Ombros (lateral)", "Costas (puxada)", "Abdômen", "Deltóides", "Trapézio", "Abdômen e core"},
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


# Fichas para quem já tem base. Não entram na sugestão pelo perfil: a pessoa escolhe sabendo o que são.
ADVANCED = {
    "Treino alemão de volume (GVT) · 3 dias": _plan(
        A=[("Supino reto com barra", 10, "10"), ("Crucifixo máquina", 3, "10-12"), ("Tríceps na polia", 3, "10-12")],
        B=[("Puxada na frente", 10, "10"), ("Remada baixa", 3, "10-12"), ("Rosca direta", 3, "10-12")],
        C=[("Leg press", 10, "10"), ("Cadeira flexora", 3, "10-12"), ("Panturrilha em pé", 3, "10-15")]),
    "Força 5×5 · 3 dias": _plan(
        A=[("Agachamento livre", 5, "5"), ("Supino reto com barra", 5, "5"), ("Remada baixa", 3, "8-10")],
        B=[("Levantamento terra romeno", 3, "6-8"), ("Desenvolvimento com barra", 5, "5"), ("Puxada na frente", 3, "8-10")],
        C=[("Leg press", 4, "6-8"), ("Supino inclinado com barra", 4, "6-8"), ("Remada curvada com barra, pegada pronada", 5, "5")]),
    "ABCDE, um grupo por dia · 5 dias": _plan(
        A=[("Supino reto com barra", 4, "8-12"), ("Supino inclinado com halteres", 4, "8-12"), ("Crucifixo máquina", 3, "10-15"),
           ("Crossover", 3, "12-15")],
        B=[("Puxada na frente", 4, "8-12"), ("Remada curvada com barra, pegada pronada", 4, "8-12"), ("Remada baixa", 3, "8-12"),
           ("Remada unilateral com halter", 3, "10-12")],
        C=[("Agachamento livre", 4, "8-12"), ("Leg press", 4, "8-12"), ("Cadeira extensora", 3, "10-15"), ("Cadeira flexora", 4, "10-15"),
           ("Panturrilha em pé", 4, "10-15")],
        D=[("Desenvolvimento com halteres", 4, "8-12"), ("Elevação lateral com halteres", 4, "10-15"), ("Abdominal na polia", 3, "10-15")],
        E=[("Rosca direta", 3, "8-12"), ("Rosca martelo", 3, "10-12"), ("Tríceps na polia", 3, "8-12"), ("Tríceps francês", 3, "10-12")]),
}
FOCUS = {
    "Pernas e glúteos · 3 dias": _plan(
        A=[("Elevação pélvica", 3, "8-12"), ("Agachamento livre", 3, "8-12"), ("Cadeira flexora", 3, "10-15"),
           ("Cadeira abdutora", 2, "12-15"), ("Abdominal no solo", 2, "10-15")],
        B=[("Puxada na frente", 3, "8-12"), ("Supino reto com halteres", 3, "8-12"), ("Remada baixa", 3, "8-12"),
           ("Elevação lateral com halteres", 2, "10-15"), ("Tríceps na polia", 2, "10-15")],
        C=[("Levantamento terra romeno", 3, "8-12"), ("Leg press", 3, "8-12"), ("Avanço com halteres", 2, "10-12"),
           ("Abdução na polia", 2, "12-15"), ("Panturrilha em pé", 3, "10-15")]),
}
ALL_TEMPLATES = TEMPLATES | FOCUS | ADVANCED

# O que é cada ficha, para quem serve e o que procurar no canal recomendado.
METHODS = {
    "Corpo inteiro · 3 dias": {
        "what": "Todo treino trabalha o corpo todo, com exercícios diferentes nos dias A, B e C. Cada músculo é treinado várias vezes por semana. "
                "Se faltar um dia, nenhum músculo fica para trás.",
        "who": "Quem começa, quem volta de uma pausa e quem treina 2 ou 3 vezes por semana.", "search": "treino full body"},
    "ABC por grupos · 3 a 6 dias": {
        "what": "Divide o corpo em três treinos. A: peito, ombros e tríceps, os músculos que empurram. B: costas e bíceps, os que puxam. C: pernas "
                "e abdômen. Enquanto um grupo trabalha, os outros descansam. Rende mais quando você repete a sequência na semana (ABCABC).",
        "who": "Quem já treina com regularidade e consegue ir 5 ou 6 vezes. Indo só 3 vezes, cada músculo treina uma vez por semana, e o corpo "
               "inteiro costuma aproveitar melhor.", "search": "treino ABC"},
    "Superior e inferior · 4 dias": {
        "what": "Dois dias para a parte de cima e dois para as pernas. Cada músculo treina duas vezes por semana, com descanso no meio.",
        "who": "Quem consegue ir 4 vezes por semana, com ou sem muita experiência.", "search": "treino upper lower"},
    "Pernas e glúteos · 3 dias": {
        "what": "Dois treinos para pernas e glúteos e um para a parte de cima. O foco é embaixo, mas costas, peito e braços não ficam esquecidos.",
        "who": "Quem quer dar prioridade a pernas e glúteos, homem ou mulher, com qualquer experiência.", "search": "treino de glúteo"},
    "Treino alemão de volume (GVT) · 3 dias": {
        "what": "O famoso 10×10: 10 séries de 10 repetições no exercício principal, sempre com o mesmo peso, e 60 a 90 segundos de descanso. "
                "Use um peso leve, cerca de 60% do seu máximo, com o qual você faria umas 20 repetições. Parece fácil no começo e fica muito "
                "difícil no fim. Faça por 4 a 6 semanas e depois mude. Nos estudos feitos até agora, 10 séries não deram mais resultado que 5.",
        "who": "Só quem já treina com regularidade, tem boa técnica e quer um período diferente. Dá muita dor muscular.",
        "search": "GVT German Volume Training"},
    "Força 5×5 · 3 dias": {
        "what": "Poucas repetições com mais peso: 5 séries de 5 nos exercícios grandes e 2 a 3 minutos de descanso. O foco é levantar mais, aos poucos.",
        "who": "Quem já domina agachamento, supino e remada com barra. Peça para alguém acompanhar as séries pesadas.", "search": "treino de força 5x5"},
    "ABCDE, um grupo por dia · 5 dias": {
        "what": "Um grupo por dia: peito, costas, pernas, ombros e braços. Muito trabalho em cada músculo, uma vez por semana.",
        "who": "Quem já tem bastante experiência e nunca falta. Se perder um dia, aquele músculo fica duas semanas sem treino.",
        "search": "treino ABCDE"},
}
TECHNIQUES = {
    "Drop-set": {"what": "Termine a série, baixe o peso em uns 20% a 30% e continue sem descansar.",
                 "who": "Na última série de exercícios simples, como rosca, extensora ou polia.", "search": "drop set"},
    "Rest-pause": {"what": "Faça a série, descanse só 10 a 20 segundos e tente mais algumas repetições com o mesmo peso.",
                   "who": "Bom quando há pouco tempo. Prefira máquinas, por segurança.", "search": "rest pause"},
    "Bi-set": {"what": "Dois exercícios seguidos, sem descanso entre eles. Exemplo: rosca direta e tríceps na polia.",
               "who": "Para encurtar o treino. É mais fácil com músculos opostos.", "search": "bi set"},
    "FST-7": {"what": "No último exercício do músculo, 7 séries de 8 a 12 repetições com só 30 a 45 segundos de descanso.",
              "who": "Quem é avançado. Use em um músculo por treino.", "search": "FST-7"},
}


def method_warning(name: str, profile: dict | None, checkins: list[dict], today: date) -> tuple[str, str] | None:
    """Ficha avançada: "stop" quando há dor recente, "warn" quando falta base."""
    if name not in ADVANCED:
        return None
    week = (today - timedelta(days=6)).isoformat()
    if any(c.get("pain") or c.get("alert") or c.get("pain_areas") for c in checkins if c["date"] >= week):
        return "stop", "Você marcou dor nos últimos 7 dias. Esta ficha exige muito. Espere passar e, se continuar, procure um profissional."
    if not profile or profile["experience"] != "regular":
        return "warn", ("Não recomendo esta ficha para quem está começando ou voltando. O volume ou a carga são altos, e o risco de se machucar "
                        "ou desistir aumenta. Fique primeiro uns 3 meses em uma ficha mais simples.")
    return None


SIMPLE = {"Peito": "peito", "Peito inclinado": "peito", "Peito (abertura)": "peito", "Costas (remada)": "costas", "Costas (puxada)": "costas",
          "Ombros": "ombros", "Ombros (lateral)": "ombros", "Bíceps": "bíceps", "Tríceps": "tríceps", "Pernas (joelho)": "pernas",
          "Quadríceps": "pernas", "Posterior e glúteo": "posterior e glúteos", "Posterior": "posterior e glúteos", "Glúteos (lateral)": "glúteos", "Panturrilha": "panturrilha",
          "Abdômen": "abdômen"}


def group_of(exercise: str) -> str | None:
    return next((group for group, names in GROUPS.items() if exercise in names), None)


def focus(items: list[dict], day: str) -> str:
    """O que o treino do dia trabalha, em palavras simples."""
    names = list(dict.fromkeys(SIMPLE[group] for item in items if item["day"] == day and (group := group_of(item["exercise"]))))
    return ", ".join(names[:-1]) + (" e " if len(names) > 1 else "") + names[-1] if names else ""


CHANNEL, CHANNEL_URL = "Leandro Twin", "https://www.youtube.com/@LeandroTwin"
GOALS = {"hypertrophy": "Ganhar massa e peso (bulking)", "fat_loss": "Emagrecer, perder gordura (cutting)",
         "recomp": "Perder gordura e ganhar músculo", "strength": "Ganhar força", "endurance": "Resistência muscular",
         "general": "Saúde e condicionamento"}
DIET = {"good": "Boa", "improve": "Dá para melhorar", "bad": "Ruim", "pro": "Já sigo um nutricionista"}
EXPERIENCE = {"new": "Estou começando", "returning": "Estou voltando depois de uma pausa", "regular": "Já treino com regularidade"}
CARDIO = ["Bicicleta", "Esteira", "Caminhada", "Corrida", "Elíptico", "Escada", "Natação"]
EFFORT = {"light": "Leve", "moderate": "Moderado", "hard": "Forte"}


# Partes do corpo que a pessoa pode priorizar ou treinar sozinhas.
AREAS = {
    "Peito": ["Peito", "Peito inclinado", "Peito (abertura)"],
    "Costas": ["Costas (puxada)", "Costas (remada)"],
    "Ombros": ["Ombros", "Ombros (lateral)"],
    "Braços": ["Bíceps", "Tríceps"],
    "Pernas e glúteos": ["Pernas (joelho)", "Posterior e glúteo", "Quadríceps", "Posterior", "Glúteos (lateral)", "Panturrilha"],
    "Abdômen": ["Abdômen"],
}
MAX_AREAS = 3


def join_areas(areas) -> str:
    return " + ".join(areas)


def _list(names) -> str:
    names = list(names)
    return " e ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)


def split_areas(name: str | None) -> list[str]:
    """As partes de um treino "só quero isso" já registrado, ou vazio quando é um dia da ficha."""
    parts = (name or "").split(" + ")
    return parts if all(part in AREAS for part in parts) else []


def _options(area: str, profile: dict | None) -> list[str]:
    """Exercícios da parte, alternando os grupos, sem os que exigem uma região com dor informada no perfil."""
    groups = [GROUPS[group] for group in AREAS[area]]
    names = [group[turn] for turn in range(max(map(len, groups))) for group in groups if turn < len(group)]
    return [name for name in names if not hurts(name, {"pain_areas": (profile or {}).get("pain_areas") or []})]


def _reps(exercise: str) -> str:
    return "8-12" if group_of(exercise) in MAIN_GROUPS else "10-15"


def only(areas: list[str], profile: dict | None) -> list[dict]:
    """Treino de hoje só com as partes escolhidas."""
    areas = areas[:MAX_AREAS]
    each, sets = {1: 5, 2: 3, 3: 2}[len(areas)], 3 if profile and profile["experience"] == "regular" else 2
    return [{"day": join_areas(areas), "exercise": name, "sets": sets, "reps": _reps(name)}
            for area in areas for name in _options(area, profile)[:each]]


def _prioritize(items: list[dict], areas: list[str], profile: dict, sets: int) -> list[dict]:
    """Acrescenta um exercício de cada parte escolhida nos dois dias mais curtos. Não tira nada."""
    items = list(items)
    for area in areas[:MAX_AREAS]:
        extra = [name for name in _options(area, profile) if name not in {item["exercise"] for item in items}]
        order = sorted(days(items), key=lambda day: sum(item["day"] == day for item in items))
        for day, name in zip(order[:2], extra, strict=False):
            places = [index for index, item in enumerate(items) if item["day"] == day]
            # os grandes entram perto do começo; rosca, tríceps e aberturas, no fim, para não cansar antes da hora
            items.insert(places[0] + 1 if group_of(name) in MAIN_GROUPS else places[-1] + 1, {"day": day, "exercise": name, "sets": sets, "reps": _reps(name)})
    return items


def personalize(profile: dict, areas: list[str] = ()) -> tuple[str, list[dict], list[str]]:
    """Escolhe e ajusta um modelo ao perfil. Devolve nome, ficha e o motivo de cada decisão."""
    full, split, halves = TEMPLATES
    wanted, beginner = profile["days_per_week"], profile["experience"] != "regular"
    legs = list(areas) == ["Pernas e glúteos"]
    name = full if wanted <= 3 else halves if wanted == 4 or beginner else split
    reasons = [{full: f"Com {wanted} dias por semana, treinar o corpo inteiro repete cada músculo mais vezes.",
                halves: "Dividir em superior e inferior encaixa bem em 4 dias e deixa cada músculo descansar.",
                split: f"Com {wanted} dias e experiência, dá para separar por grupos e repetir a sequência."}[name]]
    if legs:
        name = next(iter(FOCUS))
        reasons = ["Dois treinos para pernas e glúteos e um para a parte de cima, para o corpo não ficar desequilibrado. "
                   "Indo mais de 3 vezes, repita a sequência."]
    if beginner and wanted > 4:
        reasons.append("Comece com 4 dias. Aumente quando estiver se recuperando bem.")
    items = [dict(item) for item in (FOCUS if legs else TEMPLATES)[name]]
    if beginner:
        for item in items:
            item["sets"] = min(item["sets"], 2)
        reasons.append("Duas séries por exercício no começo, para aprender a técnica e se recuperar.")
    reps = {"strength": ("5-8", "Repetições baixas nos primeiros exercícios, com mais carga, por causa do objetivo de força."),
            "endurance": ("12-15", "Repetições mais altas nos primeiros exercícios, por causa do objetivo de resistência.")}
    if profile["goal"] in reps and not (beginner and profile["goal"] == "strength"):
        value, reason = reps[profile["goal"]]
        for day in days(items):
            for item in [i for i in items if i["day"] == day][:2]:
                item["reps"] = value
        reasons.append(reason)
    elif profile["goal"] == "strength":
        reasons.append("Antes de buscar cargas altas, firme a técnica com 8 a 12 repetições.")
    if profile["goal"] == "recomp":
        reasons.append("Perder gordura e ganhar músculo ao mesmo tempo é mais lento. Olhe a cintura e as cargas, não só a balança.")
    if profile["goal"] == "fat_loss":
        reasons.append("Para perder peso, a musculação ajuda a manter os músculos. O que mais pesa é a alimentação, "
                       "e bicicleta ou esteira depois do treino somam.")
    sore = {"pain_areas": profile.get("pain_areas") or []}
    safe = [item for item in items if not hurts(item["exercise"], sore)]
    if safe and len(safe) < len(items):
        items = safe
        reasons.append(f"Tirei o que costuma exigir: {', '.join(sore['pain_areas']).lower()}. "
                       "Quando um profissional liberar, refaça a entrevista na aba Ficha e esses exercícios voltam.")
    if profile["minutes"] < 45:
        items = [item for day in days(items) for item in [i for i in items if i["day"] == day][:4]]
        reasons.append("Até 4 exercícios por dia, para caber no seu tempo" + (", mais os da parte que você escolheu." if areas and not legs else "."))
    if areas and not legs:
        items = _prioritize(items, list(areas), profile, 2 if beginner else 3)
        chosen = _list(areas[:MAX_AREAS]).lower()
        reasons.insert(0, f"Mais exercícios para {chosen}. As outras partes do corpo continuam na ficha.")
        name = f"{name} · mais {chosen}"[:80]
    if profile.get("limitation") or sore["pain_areas"]:
        reasons.append("Você informou dor ou lesão. Mostre esta ficha a um profissional antes de começar.")
    return name, items, reasons


def how_to_train(profile: dict) -> list[tuple[str, str]]:
    """Técnicas para treinar melhor, conforme a entrevista."""
    months, goal, experience = profile.get("months_off") or 0, profile["goal"], profile["experience"]
    tips = []
    if experience == "returning":
        away = f"Você ficou {months} {'mês' if months == 1 else 'meses'} sem treinar. " if months else ""
        tips.append(("Primeiras 2 semanas", f"{away}Não tente voltar com as cargas antigas. Use pesos leves, que deixem 4 ou mais repetições "
                                            "sobrando. Dor muscular nos primeiros dias é comum; dor na articulação, não."))
    elif experience == "new":
        tips.append(("Primeiras semanas", "O foco é aprender o movimento. Use pesos leves, que deixem 4 ou mais repetições sobrando, "
                                          "e peça para alguém da academia conferir sua postura."))
    tips += [
        ("Aquecimento", "Antes do primeiro exercício, faça 1 ou 2 séries dele com cerca de metade do peso."),
        ("Execução", "Desça o peso devagar, em 2 a 3 segundos, sem balançar o corpo. Vá até onde consegue sem dor."),
        ("Descanso", {"strength": "2 a 4 minutos entre as séries dos exercícios principais, para manter a força.",
                      "endurance": "Cerca de 1 minuto entre as séries."}.get(goal, "1 a 2 minutos entre as séries; um pouco mais nas pernas.")),
        ("Quando subir a carga", "Quando completar todas as repetições em todas as séries, com 3 sobrando, em dois treinos seguidos. "
                                 "Suba o menor peso disponível. O app avisa."),
    ]
    if experience == "regular":
        tips.append(("Técnicas avançadas", "Drop-set e similares são opcionais. Se usar, só na última série de um exercício simples, "
                                           "como rosca ou extensora, e não em todo treino."))
    else:
        tips.append(("Técnicas avançadas", "Deixe drop-set e treino até a falha para depois. Agora, constância e boa execução rendem mais."))
    kinds = profile.get("cardio") or []
    choice = f" Você gosta de {' e '.join(kinds).lower()}: comece por aí." if kinds else ""
    start = "Comece com 10 a 20 minutos leves" if experience != "regular" else "Faça 20 a 30 minutos"
    tips.append(("Bicicleta ou esteira", f"{start}, de preferência depois da musculação ou em outro dia.{choice}"))
    return tips


REST = {"strength": 180, "endurance": 60}  # segundos entre séries; 120 para os outros objetivos
RESTS = {60: "1 min", 90: "1 min 30", 120: "2 min", 180: "3 min"}


def workout_summary(entries: list[dict], workouts: list[dict], today: date) -> dict:
    """Resumo do treino de hoje e os recordes de carga em relação aos treinos anteriores."""
    best: dict[str, float] = {}
    for workout in workouts:
        if workout["date"] < today.isoformat():
            for entry in workout["entries"]:
                best[entry["exercise"]] = max(best.get(entry["exercise"], 0), entry["loadKg"])
    now: dict[str, float] = {}
    for entry in entries:
        now[entry["exercise"]] = max(now.get(entry["exercise"], 0), entry["loadKg"])
    return {"exercises": len(now), "sets": len(entries), "volume": round(sum(e["reps"] * e["loadKg"] for e in entries)),
            "records": [name for name, load in now.items() if name in best and load > best[name]]}


def _records(workouts: list[dict], first: str, last: str) -> list[str]:
    """Exercícios em que a maior carga do período passou de tudo o que veio antes."""
    before: dict[str, float] = {}
    during: dict[str, float] = {}
    for workout in workouts:
        target = before if workout["date"] < first else during if workout["date"] <= last else {}
        for entry in workout["entries"]:
            target[entry["exercise"]] = max(target.get(entry["exercise"], 0), entry["loadKg"])
    return [name for name, load in during.items() if name in before and load > before[name]]


def week_summary(workouts: list[dict], cardio: list[dict], items: list[dict], today: date) -> tuple[str, str | None]:
    """A semana (de segunda a domingo) em uma frase, e a anterior, quando já havia registros. Informa, não cobra."""
    def count(number, one, many):
        return f"{number} {one if number == 1 else many}"

    def read(monday, planned):
        first, last = monday.isoformat(), (monday + timedelta(days=6)).isoformat()
        trained = len({w["date"] for w in workouts if first <= w["date"] <= last})
        minutes = sum(c["minutes"] for c in cardio if first <= c["date"] <= last)
        records = _records(workouts, first, last)
        if planned and trained < planned:
            text = f"{trained} de {count(planned, 'treino', 'treinos')} da ficha"
        else:
            text = count(trained, "treino", "treinos") + (", a ficha completa" if planned else "")
        parts = [text, f"{count(minutes, 'minuto', 'minutos')} de cardio"]
        if records:
            parts.append(count(len(records), "recorde de carga", "recordes de carga"))
        return parts, records

    def sentence(parts):
        # A vírgula fecha o aposto de "3 treinos, a ficha completa, e ...".
        glue = ", e " if len(parts) == 2 and "," in parts[0] else " e "
        return ", ".join(parts[:-1]) + glue + parts[-1]

    monday = today - timedelta(days=today.weekday())
    parts, records = read(monday, len(days(items)))
    now = f"Nesta semana: {sentence(parts)}" + (f" ({', '.join(records)})" if 0 < len(records) <= 2 else "") + "."
    previous = monday - timedelta(days=7)
    dates = [row["date"] for row in [*workouts, *cardio]]
    if not any(day < monday.isoformat() for day in dates):
        return now, None
    if not any(previous.isoformat() <= day < monday.isoformat() for day in dates):
        return now, "Na semana passada, nada registrado."
    return now, f"Na semana passada, inteira: {sentence(read(previous, 0)[0])}."


def cardio_week(rows: list[dict], today: date) -> str:
    """Quanto de atividade aeróbica nos últimos 7 dias, com a referência geral da OMS para adultos."""
    since = (today - timedelta(days=6)).isoformat()
    total = sum(row["minutes"] for row in rows if row["date"] >= since)
    goal = "A OMS recomenda pelo menos 150 minutos moderados por semana para adultos"
    if total >= 150:
        return f"Últimos 7 dias: {total} minutos. {goal}. Boa!"
    return f"Últimos 7 dias: {total} minutos. {goal}. Chegue lá aos poucos."


def body_fat(profile: dict | None, row: dict) -> float | None:
    """Estimativa por fita métrica (fórmula da Marinha dos EUA). Pode errar alguns pontos; serve para tendência."""
    if not profile or not profile.get("sex") or not profile.get("height_cm"):
        return None
    waist, neck, hip, height = (float(value) if value is not None else None for value in
                                (row.get("waist_cm"), row.get("neck_cm"), row.get("hip_cm"), profile["height_cm"]))
    if waist is None or neck is None:
        return None
    if profile["sex"] == "male":
        if waist <= neck:
            return None
        density = 1.0324 - 0.19077 * math.log10(waist - neck) + 0.15456 * math.log10(height)
    else:
        if hip is None or waist + hip <= neck:
            return None
        density = 1.29579 - 0.35004 * math.log10(waist + hip - neck) + 0.22100 * math.log10(height)
    value = 495 / density - 450
    return round(value, 1) if 2 <= value <= 60 else None


def latest(checkins: list[dict], field: str) -> float | None:
    return next((float(c[field]) for c in checkins if c.get(field) is not None), None)


def _underweight(profile: dict, checkins: list[dict]) -> bool:
    weight, height = latest(checkins, "weight_kg"), profile.get("height_cm")
    return bool(weight and height) and weight / (float(height) / 100) ** 2 < 18.5


def health_alerts(profile: dict, checkins: list[dict]) -> list[str]:
    """Situações em que a pessoa deve procurar um profissional antes de seguir o app."""
    alerts = []
    if profile.get("limitation"):
        alerts.append("**Procure um médico antes de treinar.** Você informou problema no coração, pressão alta, lesão ou outra "
                      "restrição. O app não sabe avaliar isso: só um médico pode dizer se você pode treinar e com quais cuidados.")
    if _underweight(profile, checkins):
        alerts.append("**Seu peso está abaixo do esperado para a sua altura.** Antes de treinar para emagrecer ou mudar a "
                      "alimentação, converse com um médico ou nutricionista.")
    return alerts


FOOD = {"hypertrophy": "Para ganhar massa (bulking), o corpo precisa de um pouco mais de energia do que gasta, com proteína todos os dias. "
                       "Se a cintura subir rápido, está sobrando demais.",
        "fat_loss": "Para perder gordura (cutting), o corpo precisa receber um pouco menos de energia do que gasta, sem cortar demais. "
                    "O treino e a proteína ajudam a manter os músculos. Pressa costuma dar fraqueza e efeito sanfona.",
        "recomp": "Para trocar gordura por músculo, a alimentação fica perto do que você gasta, com proteína todos os dias e treino constante.",
        "strength": "Para ganhar força, não treine em jejum longo nem com pouca comida: a carga depende de energia e de sono.",
        "endurance": "Para resistência, arroz, feijão, frutas e massas dão a energia do treino. Beba água antes, durante e depois.",
        "general": "Para saúde, a base é comida de verdade: arroz, feijão, legumes, frutas, ovos e carnes, com poucos ultraprocessados."}
DIET_TEXT = {"good": "Você disse que está boa. Continue assim.",
             "improve": "Você disse que dá para melhorar. Escolha uma mudança pequena por semana, como trocar o refrigerante por água.",
             "bad": "Você disse que está ruim. O treino ajuda, mas sem melhorar a alimentação o resultado aparece pouco. Comece por uma "
                    "refeição do dia.",
             "pro": "Você já segue um nutricionista. Vale o que ele orientar, não o que está aqui."}


def food_guide(profile: dict, checkins: list[dict], today: date) -> list[tuple[str, str]]:
    """Orientação geral de alimentação. Explica e estima; não define meta nem dieta."""
    result = [("Sua alimentação", DIET_TEXT[profile["diet"]])] if profile.get("diet") in DIET_TEXT else []
    if _underweight(profile, checkins):
        return [*result, ("Nutricionista", "Seu peso está abaixo do esperado para a sua altura. Por isso, não mostro contas de energia. "
                                           "Procure um médico ou nutricionista.")]
    result.append(("Seu objetivo", FOOD[profile["goal"]]))
    values = {"peso": latest(checkins, "weight_kg"), "altura": profile.get("height_cm"), "idade": profile.get("birth_year"), "sexo": profile.get("sex")}
    meaning = "É a energia que o corpo gasta em repouso, só para manter você vivo: respirar, bater o coração, manter a temperatura."
    missing = [name for name, value in values.items() if not value]
    if missing:
        text = f"{meaning} Para eu estimar a sua, falta informar: {', '.join(missing)}."
    else:  # Mifflin-St Jeor (1990); fatores usuais de atividade leve e moderada
        base = 10 * values["peso"] + 6.25 * float(values["altura"]) - 5 * (today.year - values["idade"]) + (5 if values["sexo"] == "male" else -161)
        rest, low, high = (f"{round(base * factor / 50) * 50:,}".replace(",", ".") for factor in (1, 1.375, 1.55))
        text = (f"{meaning} A sua é de cerca de **{rest} kcal por dia**. Somando o dia a dia e os treinos, o gasto total costuma ficar "
                f"entre {low} e {high} kcal. É uma estimativa, que em muita gente erra mais de 10%. Serve para entender, não é meta nem dieta.")
    advice = "Recomendo um nutricionista. É ele quem pode dizer quanto e o que comer no seu caso."
    if profile.get("limitation"):
        advice += " Com a condição de saúde que você informou, fale também com o médico **antes** de mudar a alimentação."
    return [*result, ("Taxa metabólica basal", text), ("Nutricionista", advice)]


def change_between(checkins: list[dict], field: str, today: date) -> float | None:
    """Diferença entre a primeira e a última medida dos últimos 90 dias, com ao menos 14 dias entre elas."""
    since = (today - timedelta(days=90)).isoformat()
    rows = [c for c in checkins if c["date"] >= since and c.get(field) is not None]
    if len(rows) < 2 or (date.fromisoformat(rows[0]["date"]) - date.fromisoformat(rows[-1]["date"])).days < 14:
        return None
    return round(float(rows[0][field]) - float(rows[-1][field]), 1)


def _best_sets(workouts: list[dict], exercise: str) -> list[tuple]:
    best = []
    for workout in workouts:
        sets = [(e["loadKg"], e["reps"]) for e in workout["entries"] if e["exercise"] == exercise]
        if sets:
            best.append(max(sets))
    return best


def exercises_in(workouts: list[dict]) -> list[str]:
    return list(dict.fromkeys(entry["exercise"] for workout in workouts for entry in workout["entries"]))


def _stalled(workouts: list[dict], exercise: str) -> bool:
    best = _best_sets(workouts, exercise)
    return len(best) >= 5 and max(best[:3]) <= max(best[3:6])


def measures_reading(checkins: list[dict], today: date) -> str | None:
    """O que as medidas sugerem. Medidas falam mais de alimentação e constância do que da escolha da ficha."""
    waist, weight = change_between(checkins, "waist_cm", today), change_between(checkins, "weight_kg", today)
    if waist is None:
        return None
    amount = f"{abs(waist):g} cm".replace(".", ",")
    if waist <= -1:
        return f"Sua cintura diminuiu {amount}. O conjunto está funcionando; trocar de treino não é necessário por isso."
    if waist >= 1:
        extra = " e o peso também subiu" if weight is not None and weight >= 1 else ""
        return (f"Sua cintura aumentou {amount}{extra}. Isso costuma depender mais da alimentação do que da ficha. "
                "Trocar de treino dificilmente resolve sozinho.")
    return "Sua cintura está estável. As medidas não pedem troca de treino."


def should_change(plan: dict, workouts: list[dict], checkins: list[dict], profile: dict | None, today: date) -> dict:
    """É hora de trocar de treino? Devolve veredito, motivos e o que fazer."""
    start = date.fromisoformat((plan.get("started_at") or plan["used_at"])[:10])
    weeks = max(0, (today - start).days) // 7
    done = [w for w in workouts if w["date"] >= start.isoformat()]
    trained = len({w["date"] for w in done})
    names = list(dict.fromkeys(item["exercise"] for item in plan["items"]))
    stalled = [name for name in names if _stalled(done, name)]
    improving = [name for name in names if len(best := _best_sets(done, name)) >= 2 and best[0] > best[-1]]
    time = f"há {weeks} semana(s)" if weeks else "há menos de uma semana"
    reasons = [f"Você está nesta ficha {time}, com {trained} treino(s) feito(s)."]
    if improving:
        reasons.append(f"Você melhorou em {len(improving)} exercício(s), como {improving[0]}.")
    if stalled:
        reasons.append(f"Pararam de evoluir: {', '.join(stalled)}.")
    reading = measures_reading(checkins, today)
    if reading:
        reasons.append(reading)
    week = (today - timedelta(days=6)).isoformat()
    if any(c.get("pain") for c in checkins if c["date"] >= week):
        return {"answer": "adjust", "title": "Ajuste antes de trocar", "reasons": reasons,
                "action": "Você marcou dor nesta semana. Troque só o exercício que incomoda e procure um profissional se continuar."}
    recent = len({w["date"] for w in done if w["date"] > (today - timedelta(days=28)).isoformat()})
    planned = len(days(plan["items"]))
    if weeks >= 4 and recent and recent / 4 < planned / 2 and planned > 3:
        return {"answer": "yes", "title": "Sim, vale trocar", "reasons": reasons,
                "action": f"Você treina cerca de {recent / 4:.0f} dia(s) por semana, e a ficha tem {planned}. Uma ficha de corpo inteiro "
                          "combina melhor com a sua rotina."}
    if stalled and len(stalled) * 2 >= len(names) and weeks >= 6:
        return {"answer": "yes", "title": "Sim, vale trocar", "reasons": reasons,
                "action": "Metade ou mais dos exercícios parou. Troque a ficha ou varie os exercícios que pararam."}
    if trained < 12 or weeks < 6:
        return {"answer": "no", "title": "Ainda não é hora", "reasons": reasons,
                "action": "É cedo para saber se a ficha funciona. Complete pelo menos 6 semanas e 12 treinos, subindo a carga aos poucos."}
    if stalled:
        return {"answer": "adjust", "title": "Ajuste antes de trocar", "reasons": reasons,
                "action": "A maior parte ainda funciona. Troque só os exercícios que pararam."}
    if weeks >= 16:
        return {"answer": "yes", "title": "Pode trocar, se quiser", "reasons": reasons,
                "action": "A ficha não parou de funcionar, mas já faz tempo. Variar pode ajudar na motivação. Continuar também serve."}
    return {"answer": "no", "title": "Não, continue nela", "reasons": reasons,
            "action": "A ficha ainda está funcionando. Trocar agora faria você recomeçar as cargas sem necessidade."}


# Exercícios que movem mais de uma articulação: são os que mais rendem com uma série extra.
MAIN_GROUPS = ("Peito", "Peito inclinado", "Costas (remada)", "Costas (puxada)", "Ombros", "Pernas (joelho)", "Posterior e glúteo")


def grow_plan(plan: dict, workouts: list[dict], checkins: list[dict], profile: dict | None, today: date) -> dict | None:
    """Já dá para subir para 3 séries nos principais? Só para quem começou ou voltou. Sugere; quem aplica é a pessoa."""
    main = {name for group in MAIN_GROUPS for name in GROUPS[group]}
    names = list(dict.fromkeys(i["exercise"] for i in plan["items"] if i["exercise"] in main and i["sets"] < 3))
    if not names or not profile or profile["experience"] == "regular":
        return None
    start = date.fromisoformat((plan.get("started_at") or plan["used_at"])[:10])
    week = (today - timedelta(days=6)).isoformat()
    recent = [c for c in checkins if c["date"] >= week]
    trained = {w["date"] for w in workouts if w["date"] >= start.isoformat()}
    weeks = max(0, (today - start).days) // 7
    waiting = {"exercises": names, "items": None}
    if any(c.get("pain") or c.get("alert") or c.get("pain_areas") for c in recent):
        return waiting | {"answer": "pain", "title": "Mantenha as séries por enquanto",
                          "reason": "Você marcou dor nos últimos 7 dias. Com dor, não é hora de aumentar o treino."}
    if weeks < 3 or len(trained) < 6:
        return waiting | {"answer": "early", "title": "Ainda é cedo para mais séries",
                          "reason": f"Você tem {weeks} de 3 semanas e {len(trained)} de 6 treinos nesta ficha. Quando completar, eu aviso."}
    if max(trained) < (today - timedelta(days=14)).isoformat():
        return waiting | {"answer": "early", "title": "Ainda é cedo para mais séries",
                          "reason": "Faz mais de 2 semanas que você não treina. Retome com as séries de agora; depois eu aviso."}
    if sum(c["feeling"] <= 2 for c in recent) >= 3:
        return waiting | {"answer": "tired", "title": "Mantenha as séries por enquanto",
                          "reason": "Você marcou cansaço em 3 ou mais dos últimos 7 dias. Recupere-se antes de aumentar."}
    items = [item | {"sets": 3} if item["exercise"] in names else item for item in plan["items"]]
    return {"answer": "yes", "title": "Você pode subir para 3 séries", "exercises": names, "items": items,
            "reason": f"Você está há {weeks} semanas nesta ficha, fez {len(trained)} treinos e não marcou dor nem muito cansaço "
                      "nos últimos 7 dias. O treino fica um pouco mais longo; mantenha a carga de agora."}


def all_videos(own: list[dict], ready: list[dict], profile: dict | None) -> list[dict]:
    """Os vídeos da pessoa e, se ela não desligou, os prontos. Com o mesmo nome, vale o da pessoa."""
    if (profile or {}).get("auto_videos") is False:
        return own
    names = {row["name"].casefold() for row in own}
    return [*own, *(row for row in ready if row["name"].casefold() not in names)]


def video(exercise: str, library: list[dict] = (), channel: bool = False) -> tuple[str, bool]:
    """Link e se ele é um vídeo da lista (True) ou só uma busca (False)."""
    known = {row["name"].casefold(): row["url"] for row in library}
    found = known.get(exercise.casefold()) or known.get(VIDEO_NAMES.get(exercise, "").casefold()) or VIDEOS.get(exercise)
    if found:
        return found, True
    if channel:
        return f"{CHANNEL_URL}/search?query={quote_plus(exercise)}", False
    return f"https://www.youtube.com/results?search_query={quote_plus('como fazer ' + exercise + ' execução')}", False


YOUTUBE = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}


def youtube(link: str) -> str:
    """Aceita os formatos comuns de link do YouTube e devolve https://youtu.be/ID, o único que o banco guarda."""
    text = link.strip()
    try:
        parts = urlsplit(text if "://" in text else f"https://{text}")
        host, path = (parts.netloc or "").lower(), parts.path.strip("/").split("/")
    except ValueError:
        parts, host, path = None, "", []
    ident = ""
    if parts and parts.scheme in ("http", "https"):
        if host in ("youtu.be", "www.youtu.be"):
            ident = path[0]
        elif host in YOUTUBE and path[0] == "watch":
            ident = parse_qs(parts.query).get("v", [""])[0]
        elif host in YOUTUBE and path[0] in ("shorts", "embed", "live") and len(path) > 1:
            ident = path[1]
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", ident):
        raise ValueError("Não reconheci este link. Abra o vídeo no YouTube, toque em Compartilhar, copie o link e cole aqui. "
                         "Canais e listas não funcionam.")
    return f"https://youtu.be/{ident}"


def clean_video(name: str, muscle: str | None, link: str, library: list[dict], old: str | None = None) -> dict:
    """Confere o vídeo digitado. Levanta ValueError com o que corrigir."""
    name, muscle = name.strip(), (muscle or "").strip()
    if not 1 <= len(name) <= 100:
        raise ValueError("Escreva o nome do vídeo, com até 100 letras.")
    if not 1 <= len(muscle) <= 40:
        raise ValueError("Escolha ou escreva o grupo, com até 40 letras.")
    if any(row["name"].casefold() == name.casefold() and row["name"] != old for row in library):
        raise ValueError("Já existe um vídeo com esse nome. Use outro nome ou corrija o que já está na lista.")
    return {"name": name, "muscle": muscle, "url": youtube(link)}


def hurts(exercise: str, checkin: dict | None, library: list[dict] = ()) -> bool:
    """O exercício costuma exigir alguma região marcada com dor hoje?"""
    areas = (checkin or {}).get("pain_areas") or []
    groups = {name for name, exercises in GROUPS.items() if exercise in exercises}
    groups |= {row["muscle"] for row in library if row["name"].casefold() == exercise.casefold()}
    return any(groups & PAIN_AREAS.get(area, set()) for area in areas)


def adapt_day(items: list[dict], day: str, checkin: dict | None, library: list[dict] = ()) -> dict:
    """Que treino dá para fazer hoje? Adapta o dia da ficha ao que a pessoa contou."""
    planned = [item for item in items if item["day"] == day]
    if not checkin:
        return {"title": None, "text": "", "items": planned, "skipped": []}
    if checkin.get("alert"):
        return {"title": "Hoje não treine", "items": [], "skipped": [item["exercise"] for item in planned],
                "text": "Dor no peito, falta de ar, desmaio ou tontura forte precisam de avaliação médica agora. No Brasil, o SAMU "
                        "atende pelo 192."}
    skipped = [item["exercise"] for item in planned if hurts(item["exercise"], checkin, library)]
    kept = [item for item in planned if item["exercise"] not in skipped]
    sleep = checkin.get("sleep_hours")
    title, text = "Treino completo", "Você está bem para o treino planejado."
    if checkin["feeling"] == 1 or (sleep is not None and sleep < 4):
        kept = kept[:3]
        title = "Treino curto ou descanso"
        text = ("Hoje o corpo pede menos. Faça só estes exercícios, leves, ou descanse. Um dia ruim não atrapalha sua evolução.")
    elif checkin["feeling"] == 2 or (sleep is not None and sleep < 5):
        title, text = "Treino mais leve", "Uma série a menos por exercício e sem subir carga. Amanhã você retoma."
    if skipped:
        text += f" Tirei o que costuma exigir a região com dor: {', '.join(skipped)}."
        if title == "Treino completo":
            title, text = "Treino adaptado", text.replace("Você está bem para o treino planejado. ", "")
        if not kept:
            title, text = "Melhor outro treino", "Todo este treino costuma exigir a região com dor. Escolha outro dia da ficha ou descanse."
    return {"title": title, "text": text, "items": kept, "skipped": skipped}


def best_day(items: list[dict], suggested: str, checkin: dict | None, library: list[dict] = ()) -> str:
    """Troca a ordem dos dias quando a dor atrapalha metade ou mais do treino sugerido."""
    order = days(items)
    start = order.index(suggested)

    def affected(day):
        rows = [item for item in items if item["day"] == day]
        return sum(hurts(item["exercise"], checkin, library) for item in rows) / len(rows)

    if affected(suggested) < 0.5:
        return suggested
    return min(order[start:] + order[:start], key=affected)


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
    if checkin and checkin.get("pain") and not checkin.get("pain_areas"):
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
        if _stalled(workouts, exercise):
            options = alternatives(exercise)
            swap = f" ou troque por {options[0]} por algumas semanas" if options else ""
            notes.append((f"{exercise} parou de evoluir", "Sem melhora nos últimos 3 treinos. Confira sono e técnica, reduza "
                                                          f"cerca de 10% da carga e suba de novo{swap}."))
    return notes


def ai_summary(workouts: list[dict], checkins: list[dict], plan: dict | None, today: date, profile: dict | None = None,
               cardio: list[dict] = ()) -> str:
    """Texto pronto para colar em uma IA, com as últimas quatro semanas."""
    since = (today - timedelta(days=28)).isoformat()
    data = {
        "perfil": profile,
        "ficha": {"nome": plan["name"], "inicio": (plan.get("started_at") or plan["used_at"])[:10], "itens": plan["items"]} if plan else None,
        "treinos": [{"data": w["date"], "dia": w.get("plan_day"), "series": w["entries"]}
                    for w in workouts if w["date"] >= since],
        "cardio": [{key: c[key] for key in ("date", "kind", "minutes", "effort")} for c in cardio if c["date"] >= since],
        "como_me_senti": [c for c in checkins if c["date"] >= since],
    }
    return ("Analise meu treino das últimas 4 semanas. Diga primeiro se é hora de mudar a ficha e por quê; depois, sugira ajustes.\n"
            "Explique o motivo de cada mudança e aponte o que os dados não permitem concluir. Não invente cargas. "
            "Se houver dor registrada, não sugira aumento e recomende avaliação profissional.\n"
            "Responda com a ficha ajustada em tabela: Dia, Exercício, Séries, Repetições.\n"
            "Escalas: feeling vai de 1 (muito cansado) a 5 (muito bem); rir é quantas repetições sobraram.\n\n"
            + json.dumps(data, ensure_ascii=False, separators=(",", ":")))
