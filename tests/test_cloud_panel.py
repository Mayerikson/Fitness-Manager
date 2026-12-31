import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
HAS_STREAMLIT = importlib.util.find_spec("streamlit") is not None


def app_today():
    """O dia do app, que é o de São Paulo; o computador dos testes pode estar em outro fuso."""
    return datetime.now(ZoneInfo("America/Sao_Paulo")).date()


def conta_version():
    import conta
    return conta.POLICY


@unittest.skipUnless(HAS_STREAMLIT, "streamlit não instalado")
class CloudPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "streamlit_nuvem"))
        import cloud
        cls.cloud = cloud

    @classmethod
    def tearDownClass(cls):
        sys.path.remove(str(ROOT / "streamlit_nuvem"))

    def test_secret_key_is_refused_before_any_request(self):
        with self.assertRaisesRegex(self.cloud.CloudError, "secreta"):
            self.cloud.Cloud("http://invalid.test", "sb_secret_" + "x", "a@b.c", "x")

    def test_load_history_groups_by_day(self):
        def workout(day, *loads):
            return {"date": day, "entries": [{"exercise": "Supino", "reps": 10, "loadKg": load} for load in loads]}
        rows = self.cloud.load_history([workout("2026-12-08", 25), workout("2026-12-01", 20, 22.5)], "Supino")
        self.assertEqual([(r["Data"], r["Maior carga (kg)"]) for r in rows], [("2026-12-01", 22.5), ("2026-12-08", 25)])
        self.assertEqual(rows[0]["Séries"], "10 × 20 kg, 10 × 22,5 kg")

    def test_weekly_counts_include_empty_weeks(self):
        rows = self.cloud.weekly_counts([{"date": "2026-12-28"}, {"date": "2026-12-27"}], date(2026, 12, 30), 3)
        self.assertEqual([(r["Semana"], r["Treinos"]) for r in rows],
                         [("14/12", 0), ("21/12", 1), ("28/12", 1)])

    def test_export_is_accepted_by_the_pc_and_matches_the_phone_file(self):
        from fitness_manager.db import initialize
        from fitness_manager.gym_import import import_workouts
        entry = {"exercise": "Supino", "reps": 10, "loadKg": 20, "rir": 3}
        ident = "11111111-1111-4111-8111-111111111111"
        phone = {"id": ident, "date": "2026-12-28", "completedAt": "2026-12-28T10:00:00.740Z", "entries": [entry]}
        moments = ("2026-12-28T10:00:00.74+00:00", "2026-12-28T07:00:00.74-03:00")
        panel = [{"id": ident, "date": "2026-12-28", "completed_at": moment, "entries": [entry]} for moment in moments]
        with tempfile.TemporaryDirectory() as temp:
            db = initialize(Path(temp) / "db.sqlite")
            raw = json.dumps({"format": "fitness-manager-academia", "version": 2, "workouts": [phone]}).encode()
            self.assertEqual(len(import_workouts(db, raw).imported), 1)
            again = import_workouts(db, self.cloud.export_document(panel).encode())
        self.assertEqual((again.duplicates, again.rejected), (2, []))

    def test_backup_restores_only_known_columns(self):
        from datetime import timezone
        data = {"profile": {"goal": "strength"}, "workouts": [], "plans": [], "videos": [], "privacy": [{"kind": "export"}],
                "checkins": [{"date": "2026-12-30", "feeling": 4}],
                "cardio": [{"id": "x", "date": "2026-12-30", "kind": "Esteira", "minutes": 30, "effort": "hard"}]}
        document = json.loads(self.cloud.backup(data, datetime(2026, 12, 30, tzinfo=timezone.utc)))
        document["tables"]["cardio"][0]["user_id"] = "outra-pessoa"
        tables = self.cloud.read_backup(json.dumps(document).encode())
        self.assertNotIn("user_id", tables["cardio"][0])
        self.assertEqual((tables["cardio"][0]["minutes"], tables["checkins"][0]["feeling"], tables["profile"][0]["goal"]), (30, 4, "strength"))
        for bad in (b"[]", b"{", b'{"format":"outro","version":1}', b'{"format":"fitness-manager-conta","version":1,"tables":{"cardio":[{}]}}'):
            with self.assertRaises(self.cloud.CloudError):
                self.cloud.read_backup(bad)

    def test_second_step_is_required_until_the_session_has_it(self):
        import base64
        store = self.cloud.Cloud.__new__(self.cloud.Cloud)
        for level, factor, expected in (("aal1", "f", True), ("aal2", "f", False), ("aal1", None, False)):
            body = base64.urlsafe_b64encode(json.dumps({"aal": level}).encode()).decode().rstrip("=")
            store.factor, store._access = factor, f"h.{body}.s"
            self.assertEqual(store.needs_code, expected)
        store.factor, store._access = "f", "ilegivel"
        self.assertTrue(store.needs_code)  # na dúvida, pede o código

    def test_ai_needs_the_latest_permission_of_this_version(self):
        import conta
        yes, no = ({"kind": kind, "version": conta.POLICY} for kind in ("ai_consent", "ai_revoked"))
        self.assertTrue(conta.ai_allowed([yes, no]))
        self.assertFalse(conta.ai_allowed([no, yes]))
        self.assertFalse(conta.ai_allowed([]))
        self.assertFalse(conta.ai_allowed([yes | {"version": "0"}]))
        self.assertFalse(conta.accepted([yes]))
        self.assertNotIn("{contact}", conta.policy_text())

    def test_demo_opens_without_configuration(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / "streamlit_nuvem" / "app.py"), default_timeout=30).run()
        self.assertFalse(app.metric)
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric), 4)
        self.assertIn("fictícios", app.warning[0].value)
        next(b for b in app.button if b.label == "Salvar atividade").click().run()
        self.assertFalse(app.exception)
        self.assertTrue([t for t in app.text if t.value == "Bicicleta · 30 min · moderado"])
        next(b for b in app.button if b.label == "Apagar").click().run()
        self.assertFalse([t for t in app.text if "Bicicleta · 30" in t.value])

    def open_app(self, store, secrets=None):
        """Abre a tela com uma conta fictícia, sem passar pelo login."""
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / "streamlit_nuvem" / "app.py"), default_timeout=30).run()
        app.session_state["store"] = store
        for name, value in (secrets or {}).items():
            app.secrets[name] = value
        return app.run()

    def test_copy_reminder_needs_five_workouts_and_an_old_copy(self):
        import conta
        today, five = date(2026, 12, 30), [{"id": str(n)} for n in range(5)]
        def copied(day):
            return [{"kind": "ai_consent", "created_at": "2026-12-30T10:00:00+00:00"},
                    {"kind": "export", "created_at": f"{day}T10:00:00+00:00"}]
        self.assertTrue(conta.needs_copy(five, [], today))
        self.assertFalse(conta.needs_copy(five[:4], [], today))
        self.assertTrue(conta.needs_copy(five, copied("2026-11-29"), today))
        self.assertFalse(conta.needs_copy(five, copied("2026-11-30"), today))

    def account(self, events):
        """Classe com uma conta real, sem rede e com dados fictícios."""
        demo = self.cloud.Demo(app_today())

        class Account(self.cloud.Cloud):
            def __init__(self):
                self.email, self.factor, self._refresh = "a@b.c", None, "x"

            def _rows(self, name, *_):
                rows = events if name == "privacy_events" else getattr(demo, {"profiles": "profile", "video_catalog": "catalog"}.get(name, name))()
                return [rows] if isinstance(rows, dict) else rows
        return Account

    def test_ai_is_counted_before_the_call_and_stops_at_the_limit(self):
        from unittest.mock import patch

        import ia
        Account = self.account([{"kind": kind, "version": conta_version(), "created_at": "2026-01-01"} for kind in ("ai_consent", "data_consent")])
        answer = {"feeling": 2, "sleep_hours": None, "pain": False, "pain_areas": [], "alert": False, "activities": []}

        def tell(left):
            with patch.object(self.cloud, "Cloud", Account), patch.object(ia, "understand", return_value=dict(answer)) as call, \
                    patch.object(Account, "use_ai", create=True, side_effect=[left]) as count:
                app = self.open_app(Account(), secrets={"gemini": {"key": "x"}})
                next(t for t in app.text_area if t.label == "Ou escreva").input("Dormi mal")
                next(b for b in app.button if b.label == "Entender").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(count.call_count, 1)
            return app, call.call_count

        app, calls = tell(-1)
        self.assertEqual(calls, 0)  # nada vai para o Google
        self.assertRegex(app.error[0].value, "20.*botões continuam funcionando")
        app, calls = tell(3)
        self.assertEqual((calls, len(app.error)), (1, 0))
        app, calls = tell(self.cloud.CloudError("código 404"))  # banco ainda sem a função: só a IA para
        self.assertEqual((calls, len(app.error)), (0, 1))
        self.assertTrue(app.metric)

    def test_own_key_replaces_the_shared_one_and_does_not_use_the_daily_limit(self):
        from unittest.mock import patch

        import ia
        Account = self.account([{"kind": kind, "version": conta_version(), "created_at": "2026-01-01"} for kind in ("ai_consent", "data_consent")])
        answer = {"feeling": 2, "sleep_hours": None, "pain": False, "pain_areas": [], "alert": False, "activities": []}
        with patch.object(self.cloud, "Cloud", Account), patch.object(ia, "check_key") as check, \
                patch.object(ia, "understand", return_value=answer) as call, patch.object(Account, "use_ai") as count:
            app = self.open_app(Account(), secrets={"gemini": {"key": "do-dono", "emails": ["dono@b.c"]}})
            self.assertFalse([b for b in app.button if b.label == "Entender"])  # a chave do dono não serve a outra conta
            self.press(app, "Conhecer o modo inteligente")
            next(t for t in app.text_input if t.label.startswith("Cole a sua chave")).input("chave-de-teste-inventada-123")
            self.press(app, "Testar e ligar")
            check.assert_called_once_with("chave-de-teste-inventada-123")
            self.press(app, "← Voltar ao treino")
            next(t for t in app.text_area if t.label == "Ou escreva").input("Dormi mal")
            self.press(app, "Entender")
            self.assertEqual(call.call_args.args[1], "chave-de-teste-inventada-123")
            self.assertFalse(count.called)

    def test_shared_key_still_serves_who_is_listed(self):
        from unittest.mock import patch
        Account = self.account([{"kind": kind, "version": conta_version(), "created_at": "2026-01-01"} for kind in ("ai_consent", "data_consent")])
        for section in ({"key": "x"}, {"key": "x", "emails": ["A@b.c"]}):
            with patch.object(self.cloud, "Cloud", Account):
                app = self.open_app(Account(), secrets={"gemini": section})
            self.assertTrue([b for b in app.button if b.label == "Entender"], section)

    def test_help_explains_the_modes_and_answers_questions(self):
        import ajuda
        app = self.open_app(self.cloud.Demo(app_today()))
        self.press(app, "Como usar")
        self.assertLessEqual({question for question, _ in ajuda.FAQ}, {e.label for e in app.expander})
        self.press(app, "Modo inteligente")
        self.assertTrue([m for m in app.markdown if "Modo normal" in m.value])

    def test_who_was_away_is_welcomed_without_blame(self):
        from datetime import timedelta

        import ajuda
        today = date(2026, 12, 30)
        text = lambda days: ajuda.welcome_back([{"date": (today - timedelta(days=days)).isoformat()}], today)  # noqa: E731
        self.assertIsNone(ajuda.welcome_back([], today))
        self.assertIsNone(text(9))
        self.assertIn("15 dias", text(15))
        self.assertIn("Recomece leve", text(30))
        for body, source, link in ajuda.MESSAGES:
            self.assertEqual(bool(source), bool(link))
            self.assertTrue(source or "%" not in body, body)  # número só com fonte

    def test_copy_reminder_opens_the_account_and_leaves_after_the_copy(self):
        from datetime import timezone
        from unittest.mock import patch
        events = [{"kind": "data_consent", "version": conta_version(), "created_at": "2026-01-01T10:00:00+00:00"}]
        cloud, Account = self.cloud, self.account(events)
        with patch.object(cloud, "Cloud", Account):
            app = self.open_app(Account())
            self.assertFalse(app.exception)
            next(b for b in app.button if b.key == "copy-reminder").click().run()
            self.assertIn("Conta e privacidade", [s.value for s in app.subheader])
            events.insert(0, {"kind": "export", "version": conta_version(), "created_at": datetime.now(timezone.utc).isoformat()})
            del app.session_state["data"]
            next(b for b in app.button if b.label == "← Voltar ao treino").click().run()
        self.assertFalse(app.exception)
        self.assertFalse([b for b in app.button if b.key == "copy-reminder"])

    def test_demo_has_no_copy_reminder(self):
        app = self.open_app(self.cloud.Demo(app_today()))
        self.assertTrue(app.tabs)
        self.assertFalse([b for b in app.button if b.key == "copy-reminder"])

    def test_evolution_opens_with_the_week_even_without_data(self):
        store = self.cloud.Demo(app_today())
        full = self.open_app(store)
        self.assertTrue([m for m in full.markdown if m.value.startswith("**Nesta semana:")])
        store._workouts, store._checkins, store._cardio = [], [], []
        empty = self.open_app(store)
        self.assertFalse(empty.exception)
        self.assertTrue([m for m in empty.markdown if m.value.startswith("**Nesta semana: 0 de 3")])

    def test_person_adds_fixes_and_deletes_a_video(self):
        store = self.cloud.Demo(app_today())
        store._videos = []
        app = self.open_app(store)

        def field(items, label):
            return next(i for i in items if i.label == label)

        def press(label):
            field(app.button, label).click().run()
            self.assertFalse(app.exception)

        field(app.text_input, "Nome do vídeo").input("Leg press")
        field(app.selectbox, "Grupo do vídeo").select("Quadríceps")
        field(app.text_input, "Link do YouTube").input("https://vimeo.com/1")
        press("Adicionar vídeo")
        self.assertIn("YouTube", app.error[0].value)
        self.assertEqual(store.videos(), [])
        field(app.text_input, "Link do YouTube").input("https://www.youtube.com/watch?v=abc_DEF-123")
        press("Adicionar vídeo")
        self.assertEqual(store.videos(), [{"name": "Leg press", "muscle": "Quadríceps", "url": "https://youtu.be/abc_DEF-123"}])
        self.assertFalse(app.get("video"))  # nada carrega antes de a pessoa pedir
        field(app.selectbox, "Qual vídeo?").select_index(0).run()
        self.assertFalse(app.get("video"))
        field(app.text_input, "Nome").input("Leg press 45")
        press("Salvar correção")
        self.assertEqual([v["name"] for v in store.videos()], ["Leg press 45"])
        field(app.selectbox, "Qual vídeo?").select_index(0).run()
        press("Apagar vídeo")
        self.assertEqual(store.videos(), [])

    def test_renaming_a_video_saves_the_new_one_before_deleting_the_old(self):
        store, calls = self.cloud.Cloud.__new__(self.cloud.Cloud), []
        store._table = lambda method, name, **options: calls.append((method, options["params"]))
        store.save_video({"name": "Leg press", "muscle": "Pernas", "url": "https://youtu.be/abc_DEF-123"}, "Leg")
        self.assertEqual(calls, [("POST", {"on_conflict": "user_id,name"}), ("DELETE", {"name": "eq.Leg"})])
        store.save_video({"name": "Leg press"}, "Leg press")
        self.assertEqual(len(calls), 3)

    def test_password_link_answers_the_same_with_or_without_an_account(self):
        from unittest.mock import Mock, patch

        import requests
        answers = []
        for status in (200, 400, 429, 500):  # recusas do serviço de e-mail só acontecem quando a conta existe
            with patch.object(self.cloud.requests, "post", return_value=Mock(status_code=status, ok=status == 200)) as post, \
                    patch.object(self.cloud.time, "sleep") as sleep:
                answers.append(self.cloud.ask_password_link("https://x.test/", "sb_publishable_x", " a@b.c ", "https://y.test/nova-senha.html"))
            self.assertEqual(post.call_args.args, ("https://x.test/auth/v1/recover",))
            self.assertEqual(post.call_args.kwargs["params"], {"redirect_to": "https://y.test/nova-senha.html"})
            self.assertEqual(post.call_args.kwargs["json"], {"email": "a@b.c"})
            self.assertTrue(sleep.called)  # o tempo de resposta também não deve denunciar a conta
        self.assertEqual(answers, [None] * 4)
        with patch.object(self.cloud.requests, "post", side_effect=requests.ConnectionError), self.assertRaises(self.cloud.CloudError):
            self.cloud.ask_password_link("https://x.test", "sb_publishable_x", "a@b.c", "https://y.test/")

    def test_forgot_password_is_off_until_configured(self):
        from unittest.mock import patch

        from streamlit.testing.v1 import AppTest

        def login(**extra):
            app = AppTest.from_file(str(ROOT / "streamlit_nuvem" / "app.py"), default_timeout=30)
            app.secrets["supabase"] = {"url": "https://x.test", "key": "sb_publishable_x"} | extra
            app.session_state["signed_out"] = True  # não tenta o login lembrado
            app.run()
            self.assertTrue([b for b in app.button if b.label == "Entrar"])
            return app

        self.assertFalse([b for b in login().button if b.label == "Enviar link"])
        self.assertFalse([b for b in login(reset_url="http://sem-cadeado.test").button if b.label == "Enviar link"])
        app = login(reset_url="https://y.test/nova-senha.html")
        with patch.object(self.cloud, "ask_password_link") as ask:
            next(t for t in app.text_input if t.label == "E-mail da conta").input("a@b.c")
            next(b for b in app.button if b.label == "Enviar link").click().run()
        self.assertFalse(app.exception)
        ask.assert_called_once_with("https://x.test", "sb_publishable_x", "a@b.c", "https://y.test/nova-senha.html")
        self.assertIn("Se houver uma conta", app.success[0].value)

    def test_first_interview_saves_measures_and_asks_for_the_doctor(self):
        store = self.cloud.Demo(app_today())
        store._profile, store._plans, store._checkins, store._workouts = None, [], [], []
        app = self.open_app(store)

        def field(items, label):
            return next(i for i in items if i.label.startswith(label))

        self.assertIsNone(field(app.radio, "Como está seu treino").value)  # nada vem escolhido pela pessoa
        field(app.button, "Montar meu treino").click().run()
        self.assertIn("objetivo", app.error[0].value)
        self.assertIsNone(store.profile())
        field(app.selectbox, "O que você quer").select("fat_loss")
        field(app.radio, "Como está seu treino").set_value("returning")
        field(app.number_input, "Idade").set_value(40)
        field(app.number_input, "Peso").set_value(82.5)
        field(app.number_input, "Altura").set_value(175.0)
        field(app.number_input, "Cintura").set_value(92.0)
        field(app.checkbox, "Tenho problema no coração").check()
        field(app.button, "Montar meu treino").click().run()
        self.assertFalse(app.exception)
        saved = store.checkins()[0]
        self.assertEqual((saved["weight_kg"], saved["waist_cm"], saved["neck_cm"]), (82.5, 92.0, None))
        self.assertEqual(store.profile()["birth_year"], app_today().year - 40)
        self.assertNotIn("weight_kg", store.profile())
        self.assertIn("médico", app.error[0].value)
        self.assertTrue(field(app.button, "Começar com esta ficha").disabled)
        field(app.checkbox, "Um médico me avaliou").check().run()
        field(app.button, "Começar com esta ficha").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(store.plans()), 1)
        self.assertEqual([e["kind"] for e in store.privacy()], ["medical_ok"])

    def press(self, app, label):
        next(b for b in app.button if b.label == label).click().run()
        self.assertFalse(app.exception)

    def test_refused_video_can_be_replaced_and_stays_saved(self):
        store = self.cloud.Demo(app_today())
        store._videos = []
        store._catalog = [{"name": "Agachamento Livre", "muscle": "Coxas", "url": "https://youtu.be/abc_DEF-123"}]
        app = self.open_app(store)
        self.press(app, "Vamos treinar")
        self.press(app, "Como se faz?")
        self.press(app, "Não, quero outro")
        link = next(t for t in app.text_input if t.label.startswith("Cole o link"))
        link.input("https://vimeo.com/1")
        self.press(app, "Salvar para este exercício")
        self.assertEqual((store.videos(), len(app.error)), ([], 1))
        next(t for t in app.text_input if t.label.startswith("Cole o link")).input("https://www.youtube.com/watch?v=abc_DEF-999")
        self.press(app, "Salvar para este exercício")
        self.assertEqual(store.videos(), [{"name": "Agachamento livre", "muscle": "Pernas (joelho)", "url": "https://youtu.be/abc_DEF-999"}])
        self.assertTrue([m for m in app.markdown if "vídeo que você salvou" in m.value])
        self.press(app, "Voltar ao do Leandro Twin")
        self.assertEqual(store.videos(), [])

    def test_names_typed_by_the_person_never_become_html(self):
        import visual
        bad = [{"day": "A", "exercise": "<img src=x onerror=alert(1)>", "sets": 3, "reps": "<b>8"}]
        page = visual.day_panel("<script>", "peito", bad) + visual.current_move(bad[0]["exercise"], 1, 3, "<i>8")
        for tag in ("<img", "<script", "<b>8", "<i>8"):
            self.assertNotIn(tag, page)

    def test_bar_gets_one_plate_for_each_finished_exercise(self):
        import visual
        bar = visual.loaded_bar([3, 1, 0], [3, 2, 2], 1)
        self.assertEqual((bar.count('"on"'), bar.count("--part:50%"), bar.count("<i></i>")), (1, 1, 1))
        self.assertIn("1 de 3 exercícios", bar)

    def test_saving_a_set_reads_again_only_the_workouts(self):
        reads, original = [], self.cloud.Demo

        class Counting(original):
            pass
        for name in ("workouts", "checkins", "plans", "profile", "cardio", "videos", "privacy", "catalog"):
            def read(store, name=name):
                reads.append(name)
                return getattr(original, name)(store)
            setattr(Counting, name, read)
        from unittest.mock import patch
        with patch.object(self.cloud, "Demo", Counting):
            app = self.open_app(Counting(app_today()))
            self.assertEqual(len(reads), 8)
            self.press(app, "Vamos treinar")
            self.assertEqual(len(reads), 8)
            reads.clear()
            self.press(app, "Salvar série")
        self.assertEqual(set(reads), {"workouts"})

    def test_expired_session_is_renewed_once_by_parallel_reads(self):
        import threading
        from concurrent.futures import ThreadPoolExecutor
        from types import SimpleNamespace
        store = self.cloud.Cloud.__new__(self.cloud.Cloud)
        store.key, store._access, store._expires, store._lock, renewals = "k", "velho", 9e12, threading.Lock(), []

        def send(method, path, headers, **_):
            good = headers["Authorization"] == "Bearer novo"
            return SimpleNamespace(status_code=200 if good else 401, ok=good)

        def renew():
            renewals.append(1)
            store._access = "novo"
        store._send, store._renew = send, renew
        with ThreadPoolExecutor(8) as pool:
            self.assertTrue(all(answer.ok for answer in pool.map(lambda _: store._table("GET", "x"), range(8))))
        self.assertEqual(len(renewals), 1)

    def test_workout_starts_with_a_button_and_a_timer(self):
        app = self.open_app(self.cloud.Demo(app_today()))
        self.assertFalse([b for b in app.button if b.label == "Salvar série"])
        self.press(app, "Vamos treinar")
        self.assertTrue([b for b in app.button if b.label == "Salvar série"])
        self.press(app, "Salvar série")
        self.assertTrue([b for b in app.button if b.label == "Salvar série"])  # depois da primeira série, continua no treino

    def test_new_person_can_choose_legs_and_glutes(self):
        store = self.cloud.Demo(app_today())
        store._plans, store._checkins, store._workouts = [], [], []
        app = self.open_app(store)
        next(c for c in app.get("button_group") if c.label.startswith("Quer dar prioridade")).set_value(["Pernas e glúteos"]).run()
        self.press(app, "Começar com esta ficha")
        self.assertIn("glúteos", store.plans()[0]["name"])

    def test_person_trains_only_the_chosen_parts_and_comes_back_to_them(self):
        store = self.cloud.Demo(app_today())
        app = self.open_app(store)
        next(c for c in app.get("button_group") if c.label == "Qual treino fazer?").set_value("Só quero…").run()
        self.assertFalse(app.exception)
        next(c for c in app.get("button_group") if c.label.startswith("O que você quer treinar")).set_value(["Peito", "Braços"]).run()
        self.press(app, "Vamos treinar")
        self.press(app, "Salvar série")
        saved = store.workouts()[0]
        self.assertEqual((saved["plan_day"], saved["entries"][-1]["exercise"]), ("Peito + Braços", "Supino reto com barra"))
        again = self.open_app(store)  # abriu de novo no meio do treino
        self.assertFalse(again.exception)
        self.assertTrue([s for s in again.subheader if s.value == "Peito + Braços"])

    def test_first_time_shows_the_drawing_and_asks_if_the_person_knows(self):
        store = self.cloud.Demo(app_today())
        store._workouts = []
        app = self.open_app(store)
        self.press(app, "Vamos treinar")
        self.assertTrue([m for m in app.markdown if "Você sabe fazer este exercício?" in m.value])
        self.assertTrue([c for c in app.caption if "https://repdb.co" in c.value])
        self.press(app, "Me ensina")
        self.assertTrue([m for m in app.markdown if "**Evite:**" in m.value])
        self.assertFalse(app.get("video"))  # o vídeo só carrega quando a pessoa pede
        self.press(app, "Entendi, vamos lá")
        self.assertFalse([m for m in app.markdown if "**Evite:**" in m.value])
        self.press(app, "Como se faz?")
        self.assertTrue([m for m in app.markdown if "**Evite:**" in m.value])

    def test_serious_sign_pauses_the_training_until_a_doctor_clears_it(self):
        yesterday = (app_today() - timedelta(days=1)).isoformat()
        for label, events, alert in (("Já fui avaliado por um médico e liberado", ["medical_ok"], True), ("Marquei sem querer", [], False)):
            store = self.cloud.Demo(app_today())
            store.save_checkin({"date": yesterday, "feeling": 3, "alert": True, "pain": True, "pain_areas": [], "note": None})
            app = self.open_app(store)
            self.assertIn("Treino pausado", app.error[0].value)
            self.assertFalse([b for b in app.button if b.label in ("Vamos treinar", "Salvar série")])
            self.press(app, label)
            self.assertTrue([b for b in app.button if b.label == "Vamos treinar"])
            self.assertEqual([e["kind"] for e in store.privacy()], events)
            self.assertIs(next(c for c in store.checkins() if c["date"] == yesterday)["alert"], alert)

    def test_find_an_exercise_by_the_drawing(self):
        app = self.open_app(self.cloud.Demo(app_today()))
        self.press(app, "Crossover")
        self.assertTrue([m for m in app.markdown if "como em um abraço" in m.value or "Junte as mãos na frente do corpo" in m.value])
        self.assertTrue([t for t in app.toggle if t.label == "Ver o vídeo"] or app.get("link_button"))

    def test_every_exercise_of_the_catalog_has_instructions(self):
        import coach
        import execucao
        self.assertEqual(set(execucao.GUIDE), set(coach.CATALOG))
        files = set()
        for name in coach.CATALOG:
            guide = execucao.guide(name)
            self.assertTrue(guide["posture"] and guide["movement"] and guide["avoid"])
            for path in filter(None, (guide["image"], guide["tile"])):
                self.assertTrue(Path(path).is_file(), path)
                files.add(Path(path).name)
        self.assertEqual({path.name for path in execucao.FOLDER.glob("*.webp")}, files)  # nenhum desenho sobrando
        self.assertEqual(execucao.guide("Peck Deck / Crucifixo Na Máquina")["name"], "Crucifixo máquina")
        self.assertIsNone(execucao.guide("Exercício inventado"))
        self.assertEqual(sorted(n for names in execucao.by_area(coach.AREAS).values() for n in names), sorted(coach.CATALOG))

    def test_ready_videos_appear_in_the_workout_without_searching(self):
        store = self.cloud.Demo(app_today())
        store._videos = []
        store._catalog = [{"name": "Agachamento Livre", "muscle": "Coxas", "url": "https://youtu.be/abc_DEF-123"}]
        app = self.open_app(store)
        self.press(app, "Vamos treinar")
        self.press(app, "Como se faz?")
        self.assertTrue([m for m in app.markdown if "Recomendamos o vídeo do Leandro Twin" in m.value])
        self.assertFalse(app.get("video"))
        self.press(app, "Ver agora")
        self.assertEqual(len(app.get("video")), 1)
        next(t for t in app.toggle if t.label.startswith("Vídeos automáticos")).set_value(False).run()
        self.assertFalse(app.exception)
        self.assertIs(store.profile()["auto_videos"], False)

    def test_applying_more_sets_keeps_the_start_of_the_plan(self):
        store = self.cloud.Demo(app_today())
        store._profile["experience"] = "returning"
        store._checkins = []
        plan = store._plans[0]
        plan["items"] = [item | {"sets": 2} for item in plan["items"]]
        started = plan["started_at"]
        app = self.open_app(store)
        self.assertEqual(max(item["sets"] for item in store.plans()[0]["items"]), 2)  # nada muda sozinho
        next(b for b in app.button if b.label == "Aplicar").click().run()
        self.assertFalse(app.exception)
        saved = store.plans()
        self.assertEqual((len(saved), saved[0]["started_at"]), (1, started))
        self.assertEqual(max(item["sets"] for item in saved[0]["items"]), 3)
        self.assertFalse([b for b in app.button if b.label == "Aplicar"])


if __name__ == "__main__":
    unittest.main()
