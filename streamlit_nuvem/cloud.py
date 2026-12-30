"""Leitura dos treinos no Supabase e cálculos do painel, sem depender da tela."""
from __future__ import annotations

import base64
import json
import re
import time
from datetime import date, datetime, timedelta, timezone

import requests

PAGE = 500


class CloudError(Exception):
    """Mensagem que pode ser mostrada ao usuário."""


class SignedOut(CloudError):
    pass


def is_public_key(key: str) -> bool:
    if key.startswith("sb_secret_"):
        return False
    try:
        body = key.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))).get("role") != "service_role"
    except (IndexError, ValueError, AttributeError):
        return True


class Cloud:
    """Uma sessão autenticada. Usa a chave pública e o token do usuário; o banco aplica as permissões."""

    def __init__(self, url: str, key: str, email: str, password: str):
        if not is_public_key(key):
            raise CloudError("A chave configurada é secreta. Use a chave publicável do Supabase.")
        self.url, self.key, self.email = url.rstrip("/"), key, email
        self._authenticate("password", {"email": email, "password": password}, "E-mail ou senha incorretos.")

    def _send(self, method: str, path: str, **options):
        try:
            response = requests.request(method, self.url + path, timeout=15, **options)
        except requests.RequestException as exc:
            raise CloudError("Não foi possível falar com o banco online. Ele pode estar pausado.") from exc
        if response.status_code == 429:
            raise CloudError("Muitas tentativas. Espere alguns minutos.")
        if response.status_code >= 500:
            raise CloudError("O banco online não respondeu. Ele pode estar pausado.")
        return response

    def _authenticate(self, grant: str, body: dict, refused: str) -> None:
        response = self._send("POST", f"/auth/v1/token?grant_type={grant}", json=body, headers={"apikey": self.key})
        if not response.ok:
            raise SignedOut(refused)
        data = response.json()
        self._access, self._refresh = data["access_token"], data["refresh_token"]
        self._expires = time.time() + data["expires_in"]

    def workouts(self) -> list[dict]:
        rows: list[dict] = []
        while True:
            if time.time() > self._expires - 60:
                self._authenticate("refresh_token", {"refresh_token": self._refresh}, "Sua sessão expirou. Entre de novo.")
            response = self._send(
                "GET", "/rest/v1/workouts",
                params={"select": "id,date,completed_at,entries", "order": "date.desc,id", "limit": PAGE, "offset": len(rows)},
                headers={"apikey": self.key, "Authorization": f"Bearer {self._access}"})
            if response.status_code == 401:
                raise SignedOut("Sua sessão expirou. Entre de novo.")
            if not response.ok:
                raise CloudError(f"O banco recusou a leitura (código {response.status_code}). Confira supabase/schema.sql.")
            page = response.json()
            rows += page
            if len(page) < PAGE:
                return rows

    def sign_out(self) -> None:
        try:
            self._send("POST", "/auth/v1/logout?scope=local",
                       headers={"apikey": self.key, "Authorization": f"Bearer {self._access}"})
        except CloudError:
            pass  # a sessão local é descartada de qualquer forma


def exercises(workouts: list[dict]) -> list[str]:
    counts: dict[str, int] = {}
    for workout in workouts:
        for name in {entry["exercise"] for entry in workout["entries"]}:
            counts[name] = counts.get(name, 0) + 1
    return sorted(counts, key=lambda name: (-counts[name], name))


def describe(entry: dict) -> str:
    text = f"{entry['reps']} × {entry['loadKg']:g} kg".replace(".", ",")
    return text + (f" (RIR {entry['rir']:g})" if entry.get("rir") is not None else "")


def load_history(workouts: list[dict], exercise: str) -> list[dict]:
    """Maior carga do exercício em cada dia, com as séries que a explicam."""
    days: dict[str, list[dict]] = {}
    for workout in workouts:
        days.setdefault(workout["date"], []).extend(e for e in workout["entries"] if e["exercise"] == exercise)
    return [{"Data": day, "Maior carga (kg)": max(e["loadKg"] for e in entries),
             "Séries": ", ".join(map(describe, entries))}
            for day, entries in sorted(days.items()) if entries]


def weekly_counts(workouts: list[dict], today: date, weeks: int = 12) -> list[dict]:
    """Treinos por semana, de segunda a domingo. Semanas sem treino aparecem com zero."""
    monday = today - timedelta(days=today.weekday())
    counts = {monday - timedelta(weeks=n): 0 for n in reversed(range(weeks))}
    for workout in workouts:
        day = date.fromisoformat(workout["date"])
        week = day - timedelta(days=day.weekday())
        if week in counts:
            counts[week] += 1
    return [{"Semana": f"{week:%d/%m}", "Treinos": count} for week, count in counts.items()]


def export_document(workouts: list[dict]) -> str:
    """Mesmo arquivo que o celular exporta, aceito por "Importar treinos do celular" no PC."""
    def moment(value: str) -> str:
        # O Postgres corta zeros da fração, e o Python 3.10 exige 3 ou 6 dígitos.
        value = re.sub(r"\.(\d+)", lambda m: "." + m.group(1)[:6].ljust(6, "0"), value.replace("Z", "+00:00"))
        utc = datetime.fromisoformat(value).astimezone(timezone.utc)
        return utc.strftime("%Y-%m-%dT%H:%M:%S.") + f"{utc.microsecond // 1000:03d}Z"
    return json.dumps({"format": "fitness-manager-academia", "version": 2, "workouts": [
        {"id": item["id"], "date": item["date"], "completedAt": moment(item["completed_at"]),
         "entries": item["entries"]} for item in workouts]}, ensure_ascii=False)


def demo_workouts(today: date) -> list[dict]:
    """Doze semanas inventadas, iguais em toda abertura."""
    result = []
    for number in range(30):
        day = today - timedelta(days=(29 - number) * 7 // 3 + 1 + (6 if number < 12 else 0))
        step = number // 6 * 2.5
        plan = [("Supino reto com barra", 30 + step), ("Remada curvada com barra, pegada pronada", 25 + step)] \
            if number % 2 else [("Agachamento livre", 40 + step * 2)]
        result.append({"id": f"00000000-0000-4000-8000-{number:012d}", "date": day.isoformat(),
                       "completed_at": f"{day}T22:00:00+00:00",
                       "entries": [{"exercise": name, "reps": 12 - part, "loadKg": load, "rir": 3 - part}
                                   for name, load in plan for part in range(3)]})
    return result[::-1]
