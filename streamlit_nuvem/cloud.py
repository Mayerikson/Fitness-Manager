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

    def __init__(self, url: str, key: str, email: str = "", password: str = "", *, refresh: str = ""):
        if not is_public_key(key):
            raise CloudError("A chave configurada é secreta. Use a chave publicável do Supabase.")
        self.url, self.key, self.email = url.rstrip("/"), key, email
        if refresh:
            self._refresh = refresh
            self._renew()
        else:
            self._authenticate("password", {"email": email, "password": password}, "E-mail ou senha incorretos.")

    @property
    def refresh_token(self) -> str:
        return self._refresh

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
        self.email = (data.get("user") or {}).get("email") or self.email

    def _renew(self) -> None:
        self._authenticate("refresh_token", {"refresh_token": self._refresh}, "Sua sessão expirou. Entre de novo.")

    def _table(self, method: str, name: str, *, headers: dict | None = None, **options):
        if time.time() > self._expires - 60:
            self._renew()
        for attempt in range(2):
            response = self._send(method, f"/rest/v1/{name}", headers={
                "apikey": self.key, "Authorization": f"Bearer {self._access}", **(headers or {})}, **options)
            if response.status_code != 401 or attempt:
                break
            self._renew()
        if not response.ok:
            raise CloudError(f"O banco recusou a operação (código {response.status_code}). Confira supabase/schema.sql.")
        return response

    def _rows(self, name: str, columns: str, order: str) -> list[dict]:
        rows: list[dict] = []
        while True:
            page = self._table("GET", name, params={
                "select": columns, "order": order, "limit": PAGE, "offset": len(rows)}).json()
            rows += page
            if len(page) < PAGE:
                return rows

    def _save(self, name: str, key: str, row: dict) -> None:
        self._table("POST", name, params={"on_conflict": f"user_id,{key}".rstrip(",")}, json=row,
                    headers={"Prefer": "resolution=merge-duplicates,return=minimal"})

    def workouts(self) -> list[dict]:
        return self._rows("workouts", "id,date,started_at,completed_at,entries,plan_day", "date.desc,started_at.desc")

    def checkins(self) -> list[dict]:
        return self._rows("checkins", "date,feeling,sleep_hours,weight_kg,pain,pain_areas,alert,note,waist_cm,neck_cm,hip_cm", "date.desc")

    def plans(self) -> list[dict]:
        return self._rows("plans", "id,name,items,used_at,started_at", "used_at.desc")

    def profile(self) -> dict | None:
        rows = self._rows("profiles", "sex,height_cm,goal,experience,days_per_week,minutes,limitation,months_off,pain_areas,cardio", "user_id")
        return rows[0] if rows else None

    def videos(self) -> list[dict]:
        return self._rows("videos", "name,muscle,url", "muscle,name")

    def cardio(self) -> list[dict]:
        return self._rows("cardio", "id,date,kind,minutes,effort", "date.desc,id")

    def save_cardio(self, row: dict) -> None:
        self._save("cardio", "id", row)

    def delete_cardio(self, row_id: str) -> None:
        self._table("DELETE", "cardio", params={"id": f"eq.{row_id}"})

    def save_profile(self, row: dict) -> None:
        self._save("profiles", "", row)

    def save_workout(self, row: dict) -> None:
        self._save("workouts", "id", row)

    def delete_workout(self, workout_id: str) -> None:
        self._table("DELETE", "workouts", params={"id": f"eq.{workout_id}"})

    def save_checkin(self, row: dict) -> None:
        self._save("checkins", "date", row)

    def save_plan(self, row: dict) -> None:
        self._save("plans", "id", row)

    def sign_out(self) -> None:
        try:
            self._send("POST", "/auth/v1/logout?scope=local",
                       headers={"apikey": self.key, "Authorization": f"Bearer {self._access}"})
        except CloudError:
            pass  # a sessão local é descartada de qualquer forma


class Demo:
    """Mesmas operações, em memória e com dados fictícios."""
    email = "demonstração"
    refresh_token = ""

    def __init__(self, today: date):
        from coach import TEMPLATES
        self._workouts = demo_workouts(today)
        self._checkins = [{"date": (today - timedelta(days=n)).isoformat(), "feeling": (4, 3, 5, 4, 2, 3)[n % 6],
                           "sleep_hours": (7.5, 6, 8)[n % 3], "weight_kg": round(80 + n * 0.05 + (n % 3) * 0.2, 1),
                           "pain": False, "note": None, "waist_cm": round(88 + n * 0.06, 1) if n % 14 == 1 else None,
                           "neck_cm": 39.0 if n % 14 == 1 else None, "hip_cm": None} for n in range(1, 60, 2)]
        self._profile = {"sex": "male", "height_cm": 175, "goal": "hypertrophy", "experience": "regular",
                         "days_per_week": 3, "minutes": 60, "limitation": False, "months_off": 0, "pain_areas": [], "cardio": ["Bicicleta"]}
        self._cardio = [{"id": f"demo-{n}", "date": (today - timedelta(days=n)).isoformat(), "kind": ("Bicicleta", "Esteira")[n % 2],
                         "minutes": 20 + n % 3 * 5, "effort": "moderate"} for n in range(2, 50, 5)]
        name = next(iter(TEMPLATES))
        self._plans = [{"id": "demo", "name": name, "items": TEMPLATES[name], "used_at": today.isoformat(),
                        "started_at": (today - timedelta(days=30)).isoformat()}]

    def workouts(self):
        return sorted(self._workouts, key=lambda row: (row["date"], row["started_at"]), reverse=True)

    def checkins(self):
        return sorted(self._checkins, key=lambda row: row["date"], reverse=True)

    def plans(self):
        return sorted(self._plans, key=lambda row: row["used_at"], reverse=True)

    def profile(self):
        return self._profile

    def videos(self):
        from coach import VIDEOS
        return [{"name": name, "muscle": "Exemplos", "url": url} for name, url in VIDEOS.items()]

    def cardio(self):
        return sorted(self._cardio, key=lambda row: row["date"], reverse=True)

    def save_cardio(self, row):
        self._cardio = self._cardio + [row]

    def delete_cardio(self, row_id):
        self._cardio = [c for c in self._cardio if c["id"] != row_id]

    def save_profile(self, row):
        self._profile = row

    def save_workout(self, row):
        self._workouts = [w for w in self._workouts if w["id"] != row["id"]] + [row]

    def delete_workout(self, workout_id):
        self._workouts = [w for w in self._workouts if w["id"] != workout_id]

    def save_checkin(self, row):
        self._checkins = [c for c in self._checkins if c["date"] != row["date"]] + [row]

    def save_plan(self, row):
        self._plans = [p for p in self._plans if p["id"] != row["id"]] + [row]

    def sign_out(self):
        pass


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


def weekly_counts(workouts: list[dict], today: date, weeks: int = 12, *, field: str | None = None, title: str = "Treinos") -> list[dict]:
    """Treinos (ou a soma de um campo) por semana, de segunda a domingo. Semanas vazias aparecem com zero."""
    monday = today - timedelta(days=today.weekday())
    counts = {monday - timedelta(weeks=n): 0 for n in reversed(range(weeks))}
    for workout in workouts:
        day = date.fromisoformat(workout["date"])
        week = day - timedelta(days=day.weekday())
        if week in counts:
            counts[week] += workout[field] if field else 1
    return [{"Semana": f"{week:%d/%m}", title: count} for week, count in counts.items()]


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
                       "started_at": f"{day}T21:00:00+00:00", "completed_at": f"{day}T22:00:00+00:00", "plan_day": None,
                       "entries": [{"exercise": name, "reps": 12 - part, "loadKg": load, "rir": 3 - part}
                                   for name, load in plan for part in range(3)]})
    return result[::-1]
