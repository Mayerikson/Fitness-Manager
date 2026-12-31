"""Leitura dos treinos no Supabase e cálculos do painel, sem depender da tela."""
from __future__ import annotations

import base64
import json
import re
import threading
import time
from datetime import date, datetime, timedelta, timezone

import requests

PAGE = 500


class CloudError(Exception):
    """Mensagem que pode ser mostrada ao usuário."""


class SignedOut(CloudError):
    pass


class WrongCode(CloudError):
    pass


# Colunas que entram na cópia dos dados e voltam na restauração.
TABLES = {
    "profile": "sex,height_cm,goal,experience,days_per_week,minutes,limitation,months_off,pain_areas,cardio,birth_year,diet,auto_videos",
    "workouts": "id,date,started_at,completed_at,entries,plan_day",
    "checkins": "date,feeling,sleep_hours,weight_kg,pain,pain_areas,alert,note,waist_cm,neck_cm,hip_cm",
    "plans": "id,name,items,used_at,started_at",
    "cardio": "id,date,kind,minutes,effort",
    "videos": "name,muscle,url",
}
KEYS = {"profile": "", "workouts": "id", "checkins": "date", "plans": "id", "cardio": "id", "videos": "name"}


def is_public_key(key: str) -> bool:
    if key.startswith("sb_secret_"):
        return False
    try:
        body = key.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))).get("role") != "service_role"
    except (IndexError, ValueError, AttributeError):
        return True


def _claim(token: str, name: str):
    try:
        body = token.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))).get(name)
    except (IndexError, ValueError, AttributeError):
        return None


def ask_password_link(url: str, key: str, email: str, reset_url: str) -> None:
    """Pede o e-mail de senha nova. Não diz se a conta existe: o serviço só recusa ou demora mais quando ela existe."""
    started = time.monotonic()
    try:
        requests.post(f"{url.rstrip('/')}/auth/v1/recover", params={"redirect_to": reset_url}, json={"email": email.strip()},
                      headers={"apikey": key}, timeout=15)
    except requests.RequestException as exc:
        raise CloudError("Não foi possível falar com o banco online. Ele pode estar pausado.") from exc
    time.sleep(max(0, 3 - (time.monotonic() - started)))


class Cloud:
    """Uma sessão autenticada. Usa a chave pública e o token do usuário; o banco aplica as permissões."""

    def __init__(self, url: str, key: str, email: str = "", password: str = "", *, refresh: str = ""):
        if not is_public_key(key):
            raise CloudError("A chave configurada é secreta. Use a chave publicável do Supabase.")
        self._http, self._used, self._lock = None, 0.0, threading.Lock()
        self.url, self.key, self.email = url.rstrip("/"), key, email
        if refresh:
            self._refresh = refresh
            self._renew()
        else:
            self._authenticate("password", {"email": email, "password": password}, "E-mail ou senha incorretos.")

    @property
    def refresh_token(self) -> str:
        return self._refresh

    def _connection(self) -> requests.Session:
        """Reaproveita a conexão: abrir uma nova a cada pedido custa mais que o próprio pedido. Parada há 30 s, ela é refeita."""
        now = time.monotonic()
        if self._http is None or now - self._used > 30:
            self._http = requests.Session()
            self._http.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=8))
        self._used = now
        return self._http

    def _send(self, method: str, path: str, **options):
        try:
            response = self._connection().request(method, self.url + path, timeout=15, **options)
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
        user = data.get("user") or {}
        self.email = user.get("email") or self.email
        self.factor = next((f["id"] for f in user.get("factors") or [] if f.get("status") == "verified"), None)

    @property
    def needs_code(self) -> bool:
        """A conta tem a segunda etapa ligada e esta sessão ainda não passou por ela."""
        return bool(self.factor) and _claim(self._access, "aal") != "aal2"

    def _auth(self, method: str, path: str, **options):
        if time.time() > self._expires - 60:
            self._renew()
        return self._send(method, f"/auth/v1/{path}", headers={"apikey": self.key, "Authorization": f"Bearer {self._access}"}, **options)

    def verify_code(self, code: str, factor: str | None = None) -> None:
        """Confere o código do autenticador e troca a sessão por uma completa."""
        factor = factor or self.factor
        code = re.sub(r"\D", "", code)
        if len(code) != 6:
            raise WrongCode("Digite os 6 números do aplicativo autenticador.")
        challenge = self._auth("POST", f"factors/{factor}/challenge")
        response = self._auth("POST", f"factors/{factor}/verify", json={"challenge_id": challenge.json().get("id"), "code": code}) \
            if challenge.ok else challenge
        if not response.ok:
            raise WrongCode("Código incorreto ou vencido. Confira o relógio do celular e tente o próximo código.")
        data = response.json()
        self._access, self._refresh = data["access_token"], data["refresh_token"]
        self._expires = time.time() + data["expires_in"]
        self.factor = factor

    def start_factor(self) -> dict:
        """Cria a segunda etapa, que só passa a valer depois de verify_code."""
        user = self._auth("GET", "user")
        for old in (user.json().get("factors") or []) if user.ok else []:
            if old.get("status") != "verified":
                self._auth("DELETE", f"factors/{old['id']}")
        response = self._auth("POST", "factors", json={"factor_type": "totp", "friendly_name": f"Autenticador {int(time.time())}",
                                                       "issuer": "Fitness Manager"})
        if not response.ok:
            raise CloudError("Não foi possível ligar a segunda etapa. Confira se ela está permitida no Supabase.")
        data = response.json()
        return {"id": data["id"], "qr": data["totp"]["qr_code"], "secret": data["totp"]["secret"]}

    def remove_factor(self) -> None:
        if not self._auth("DELETE", f"factors/{self.factor}").ok:
            raise CloudError("Não foi possível desligar a segunda etapa. Saia, entre de novo e repita.")
        self.factor = None
        self._renew()

    def check_password(self, password: str) -> bool:
        """Confere a senha sem mexer na sessão atual; a sessão criada para isso é encerrada."""
        response = self._send("POST", "/auth/v1/token?grant_type=password", json={"email": self.email, "password": password},
                              headers={"apikey": self.key})
        if response.ok:
            self._send("POST", "/auth/v1/logout?scope=local",
                       headers={"apikey": self.key, "Authorization": f"Bearer {response.json()['access_token']}"})
        return response.ok

    def change_password(self, password: str) -> None:
        if not self._auth("PUT", "user", json={"password": password}).ok:
            raise CloudError("O serviço de login recusou a senha nova. Use uma mais longa e diferente da atual.")

    def sign_out_others(self) -> None:
        if not self._auth("POST", "logout?scope=others").ok:
            raise CloudError("Não foi possível encerrar as outras sessões. Tente de novo.")

    def privacy(self) -> list[dict]:
        return self._rows("privacy_events", "kind,version,created_at", "created_at.desc")

    def record(self, kind: str, version: str) -> None:
        self._table("POST", "privacy_events", json={"kind": kind, "version": version}, headers={"Prefer": "return=minimal"})

    def restore(self, tables: dict[str, list[dict]]) -> None:
        for name, rows in tables.items():
            for start in range(0, len(rows), 200):
                self._save("profiles" if name == "profile" else name, KEYS[name], rows[start:start + 200])

    def erase(self) -> None:
        """Apaga todos os registros e mantém a conta. O banco limita o alcance às linhas da própria pessoa."""
        for name in TABLES:
            self._table("DELETE", "profiles" if name == "profile" else name, params={"user_id": "not.is.null"})

    def delete_account(self) -> None:
        self._table("POST", "rpc/delete_my_account", json={})

    def use_ai(self) -> int:
        """Conta um uso da IA no banco. Devolve quantos restam hoje, ou -1 se o limite acabou."""
        return int(self._table("POST", "rpc/use_ai", json={}).json())

    def _renew(self) -> None:
        self._authenticate("refresh_token", {"refresh_token": self._refresh}, "Sua sessão expirou. Entre de novo.")

    def _table(self, method: str, name: str, *, headers: dict | None = None, **options):
        with self._lock:
            if time.time() > self._expires - 60:
                self._renew()
        for attempt in range(2):
            token = self._access
            response = self._send(method, f"/rest/v1/{name}", headers={
                "apikey": self.key, "Authorization": f"Bearer {token}", **(headers or {})}, **options)
            if response.status_code != 401 or attempt:
                break
            with self._lock:  # com leituras ao mesmo tempo, só a primeira renova a sessão
                if self._access == token:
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

    def _save(self, name: str, key: str, row: dict | list[dict]) -> None:
        self._table("POST", name, params={"on_conflict": f"user_id,{key}".rstrip(",")}, json=row,
                    headers={"Prefer": "resolution=merge-duplicates,return=minimal"})

    def workouts(self) -> list[dict]:
        return self._rows("workouts", TABLES["workouts"], "date.desc,started_at.desc")

    def checkins(self) -> list[dict]:
        return self._rows("checkins", TABLES["checkins"], "date.desc")

    def plans(self) -> list[dict]:
        return self._rows("plans", TABLES["plans"], "used_at.desc")

    def profile(self) -> dict | None:
        rows = self._rows("profiles", TABLES["profile"], "user_id")
        return rows[0] if rows else None

    def videos(self) -> list[dict]:
        return self._rows("videos", TABLES["videos"], "muscle,name")

    def cardio(self) -> list[dict]:
        return self._rows("cardio", TABLES["cardio"], "date.desc,id")

    def catalog(self) -> list[dict]:
        """Vídeos prontos, iguais para todos. Não são dados da pessoa: ficam fora da cópia."""
        return self._rows("video_catalog", "name,muscle,url", "channel,name")

    def save_video(self, row: dict, old: str | None = None) -> None:
        """Grava o vídeo. Ao mudar o nome, o antigo só é apagado depois que o novo foi salvo."""
        self._save("videos", "name", row)
        if old and old != row["name"]:
            self.delete_video(old)

    def delete_video(self, name: str) -> None:
        self._table("DELETE", "videos", params={"name": f"eq.{name}"})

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
        from coach import TEMPLATES, VIDEOS
        self._videos = [{"name": name, "muscle": "Exemplos", "url": url} for name, url in VIDEOS.items()]
        self._catalog, self._events = [], []
        self._workouts = demo_workouts(today)
        self._checkins = [{"date": (today - timedelta(days=n)).isoformat(), "feeling": (4, 3, 5, 4, 2, 3)[n % 6],
                           "sleep_hours": (7.5, 6, 8)[n % 3], "weight_kg": round(80 + n * 0.05 + (n % 3) * 0.2, 1),
                           "pain": False, "note": None, "waist_cm": round(88 + n * 0.06, 1) if n % 14 == 1 else None,
                           "neck_cm": 39.0 if n % 14 == 1 else None, "hip_cm": None} for n in range(1, 60, 2)]
        self._profile = {"sex": "male", "height_cm": 175, "goal": "hypertrophy", "experience": "regular",
                         "days_per_week": 3, "minutes": 60, "limitation": False, "months_off": 0, "pain_areas": [], "cardio": ["Bicicleta"],
                         "birth_year": today.year - 35, "diet": "improve", "auto_videos": None}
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

    def privacy(self):
        return self._events

    def record(self, kind, version):
        self._events = [{"kind": kind, "version": version, "created_at": datetime.now(timezone.utc).isoformat()}, *self._events]

    def catalog(self):
        return self._catalog

    def videos(self):
        return sorted(self._videos, key=lambda row: (row["muscle"], row["name"]))

    def save_video(self, row, old=None):
        self._videos = [v for v in self._videos if v["name"] not in (row["name"], old)] + [row]

    def delete_video(self, name):
        self._videos = [v for v in self._videos if v["name"] != name]

    def cardio(self):
        return sorted(self._cardio, key=lambda row: row["date"], reverse=True)

    def save_cardio(self, row):
        self._cardio = self._cardio + [row]

    def delete_cardio(self, row_id):
        self._cardio = [c for c in self._cardio if c["id"] != row_id]

    def save_profile(self, row):
        self._profile = (self._profile or {}) | row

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


def backup(data: dict, now: datetime) -> str:
    """Cópia de tudo o que a conta guarda, para a pessoa levar ou restaurar."""
    tables = {name: data[name] for name in TABLES} | {"profile": [data["profile"]] if data["profile"] else []}
    return json.dumps({"format": "fitness-manager-conta", "version": 1, "exported_at": now.isoformat(), "tables": tables,
                       "autorizacoes": data.get("privacy", [])}, ensure_ascii=False, indent=1)


def read_backup(raw: bytes) -> dict[str, list[dict]]:
    """Lê uma cópia e devolve só as colunas conhecidas. O banco ainda confere cada valor."""
    if len(raw) > 20_000_000:
        raise CloudError("O arquivo é grande demais.")
    try:
        document = json.loads(raw)
        if document["format"] != "fitness-manager-conta" or document["version"] != 1:
            raise ValueError
        tables = {}
        for name, columns in TABLES.items():
            known, rows = columns.split(","), document["tables"].get(name, [])
            tables[name] = [{column: row.get(column) for column in known} for row in rows]
            if KEYS[name] and any(not row[KEYS[name]] for row in tables[name]):
                raise ValueError
        for row in tables["checkins"]:
            row["alert"] = bool(row["alert"])
        for row in tables["profile"]:
            row["months_off"] = row["months_off"] or 0
        for row in tables["cardio"]:
            row["effort"] = row["effort"] or "moderate"
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise CloudError("Este arquivo não é uma cópia completa do Fitness Manager.") from exc
    return tables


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
