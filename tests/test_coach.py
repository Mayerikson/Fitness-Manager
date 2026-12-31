import importlib.util
import json
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 30)


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "streamlit não instalado")
class CoachTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "streamlit_nuvem"))
        import coach
        cls.coach = coach

    @classmethod
    def tearDownClass(cls):
        sys.path.remove(str(ROOT / "streamlit_nuvem"))

    def workouts(self, *ago, load=20, reps=12, rir=3, plan_day=None, sets=3):
        return [{"id": str(n), "date": (TODAY - timedelta(days=n)).isoformat(), "plan_day": plan_day,
                 "entries": [{"exercise": "Supino", "reps": reps, "loadKg": load, "rir": rir}] * sets} for n in ago]

    def advise(self, workouts, checkin=None):
        return self.coach.advise(workouts, {"exercise": "Supino", "sets": 3, "reps": "8-12"}, checkin, TODAY)

    def test_advice_follows_history_and_how_the_person_feels(self):
        ready = self.workouts(2, 5)
        self.assertEqual(self.advise([])["title"], "Descubra sua carga")
        self.assertEqual(self.advise(ready)["title"], "Pode subir um pouco")
        self.assertEqual(self.advise(self.workouts(2, 5, rir=1))["title"], "Mantenha a carga")
        self.assertEqual(self.advise(self.workouts(40))["title"], "Volte com calma")
        self.assertIsNone(self.advise(self.workouts(40))["load"])
        tired = self.advise(ready, {"feeling": 2, "pain": False, "sleep_hours": None})
        self.assertEqual((tired["title"], tired["sets"]), ("Dia mais leve", 2))
        self.assertEqual(self.advise(ready, {"feeling": 5, "pain": False, "sleep_hours": 4})["title"], "Dia mais leve")
        self.assertEqual(self.advise(ready, {"feeling": 5, "pain": True})["title"], "Sem aumento de carga hoje")

    def test_next_day_rotates_and_stays_during_the_day(self):
        items = self.coach.TEMPLATES["Corpo inteiro · 3 dias"]
        self.assertEqual(self.coach.next_day(items, [], TODAY), "A")
        self.assertEqual(self.coach.next_day(items, self.workouts(2, plan_day="A"), TODAY), "B")
        self.assertEqual(self.coach.next_day(items, self.workouts(2, plan_day="C"), TODAY), "A")
        self.assertEqual(self.coach.next_day(items, self.workouts(0, 2, plan_day="B"), TODAY), "B")

    def test_templates_are_valid_and_use_the_catalog(self):
        for name, items in self.coach.ALL_TEMPLATES.items():
            rows = [{"Dia": i["day"], "Exercício": i["exercise"], "Séries": i["sets"], "Repetições": i["reps"]} for i in items]
            self.assertEqual(self.coach.clean_plan(rows), items, name)
            self.assertLessEqual({i["exercise"] for i in items}, set(self.coach.CATALOG))
        self.assertEqual(len(self.coach.CATALOG), len(set(self.coach.CATALOG)))

    def test_every_plan_explains_what_it_is_for(self):
        c = self.coach
        self.assertEqual(set(c.METHODS), set(c.ALL_TEMPLATES))
        for info in [*c.METHODS.values(), *c.TECHNIQUES.values()]:
            self.assertTrue(info["what"] and info["who"] and info["search"])
        self.assertEqual(c.focus(c.TEMPLATES["ABC por grupos · 3 a 6 dias"], "A"), "peito, ombros e tríceps")
        self.assertEqual(c.focus([{"day": "A", "exercise": "Meu exercício"}], "A"), "")

    def test_legs_and_glutes_plan_follows_the_same_rules(self):
        c = self.coach
        name, items, reasons = c.personalize(self.profile(experience="new", pain_areas=["Joelho"]), areas=["Pernas e glúteos"])
        self.assertIn("glúteos", name)
        self.assertEqual(max(i["sets"] for i in items), 2)
        self.assertFalse([i for i in items if c.hurts(i["exercise"], {"pain_areas": ["Joelho"]})])
        self.assertIn("parte de cima", reasons[0])
        lower = [i for i in c.FOCUS[name] if c.SIMPLE[c.group_of(i["exercise"])] in ("pernas", "posterior e glúteos", "glúteos", "panturrilha")]
        self.assertGreater(len(lower), len(c.FOCUS[name]) / 2)

    def test_every_group_belongs_to_one_part_of_the_body(self):
        c = self.coach
        self.assertEqual(sorted(g for groups in c.AREAS.values() for g in groups), sorted(c.GROUPS))
        self.assertLessEqual(max(len(c.join_areas(p)) for p in __import__("itertools").combinations(c.AREAS, c.MAX_AREAS)), 40)  # limite do banco

    def test_priority_adds_exercises_without_removing_any_part(self):
        c = self.coach

        def parts(items):
            return {c.SIMPLE[c.group_of(i["exercise"])] for i in items}
        for area in c.AREAS:
            for days in (3, 4, 6):
                for experience in ("new", "regular"):
                    profile = self.profile(days_per_week=days, experience=experience)
                    base, (_, items, reasons) = c.personalize(profile)[1], c.personalize(profile, [area])
                    count = lambda rows, area=area: sum(c.group_of(i["exercise"]) in c.AREAS[area] for i in rows)  # noqa: E731
                    self.assertGreater(count(items), count(base), area)
                    self.assertGreaterEqual(parts(items) & {"peito", "costas", "pernas"}, {"peito", "costas", "pernas"})
                    self.assertIn(area.lower(), reasons[0].lower())
                    self.assertEqual(max(i["sets"] for i in items) <= 2, experience == "new")
                    for day in c.days(items):
                        names = [i["exercise"] for i in items if i["day"] == day]
                        self.assertEqual(len(names), len(set(names)))
                        # rosca, tríceps e aberturas não cansam a pessoa antes dos exercícios grandes
                        if area in ("Peito", "Braços", "Ombros"):
                            big = [n for n, name in enumerate(names) if c.group_of(name) in c.MAIN_GROUPS]
                            added = [n for n, name in enumerate(names) if name not in {i["exercise"] for i in base}
                                     and c.group_of(name) not in c.MAIN_GROUPS]
                            self.assertTrue(not added or min(added) > max(big), (area, names))

    def test_only_what_the_person_wants_today(self):
        c = self.coach
        items = c.only(["Peito", "Braços"], self.profile())
        self.assertEqual({c.group_of(i["exercise"]) in c.AREAS["Peito"] + c.AREAS["Braços"] for i in items}, {True})
        self.assertEqual((len(items), {i["day"] for i in items}), (6, {"Peito + Braços"}))
        self.assertEqual({i["sets"] for i in c.only(["Costas"], self.profile(experience="returning"))}, {2})
        self.assertFalse([i for i in c.only(["Ombros"], self.profile(pain_areas=["Ombro"]))])
        self.assertEqual(c.split_areas("Peito + Braços"), ["Peito", "Braços"])
        for other in ("A", "Superior 1", None, "Peito + Nuca"):
            self.assertEqual(c.split_areas(other), [])

    def test_advanced_plans_warn_beginners_and_stop_with_pain(self):
        c, gvt = self.coach, "Treino alemão de volume (GVT) · 3 dias"
        self.assertEqual(max(i["sets"] for i in c.ALL_TEMPLATES[gvt]), 10)
        self.assertEqual(c.method_warning("ABC por grupos · 3 a 6 dias", self.profile(experience="new"), [], TODAY), None)
        self.assertEqual(c.method_warning(gvt, self.profile(), [], TODAY), None)
        for profile in (self.profile(experience="returning"), None):
            self.assertEqual(c.method_warning(gvt, profile, [], TODAY)[0], "warn")
        self.assertEqual(c.method_warning(gvt, self.profile(), self.day_rows(2, pain=True), TODAY)[0], "stop")

    def test_plan_errors_name_the_line(self):
        good = {"Dia": "A", "Exercício": "Supino", "Séries": 3, "Repetições": "8 - 12"}
        self.assertEqual(self.coach.clean_plan([good, {"Dia": None}])[0]["reps"], "8-12")
        for change in ({"Dia": ""}, {"Séries": 0}, {"Séries": None}, {"Repetições": "muitas"}, {"Repetições": "12-8"}):
            with self.assertRaisesRegex(ValueError, "Linha 2"):
                self.coach.clean_plan([good, good | change])
        with self.assertRaises(ValueError):
            self.coach.clean_plan([])

    def test_review_reads_feedback(self):
        def checkins(feeling, pain=False):
            return [{"date": (TODAY - timedelta(days=n)).isoformat(), "feeling": feeling, "pain": pain} for n in range(3)]
        items = [{"day": "A", "exercise": "Supino", "sets": 3, "reps": "8-12"}]
        self.assertEqual(self.coach.review(self.workouts(1, 3), checkins(4), items, TODAY), [])
        self.assertIn("Cansaço acumulado", [t for t, _ in self.coach.review(self.workouts(1), checkins(2), items, TODAY)])
        self.assertIn("Dor nesta semana", [t for t, _ in self.coach.review([], checkins(4, True), items, TODAY)])
        self.assertIn("Supino parou de evoluir",
                      [t for t, _ in self.coach.review(self.workouts(1, 3, 5, 8, 10, 12), [], items, TODAY)])

    def profile(self, **changes):
        return {"sex": "male", "height_cm": 175, "goal": "hypertrophy", "experience": "regular", "days_per_week": 3,
                "minutes": 60, "limitation": False} | changes

    def test_personalize_fits_the_profile(self):
        c = self.coach
        full, split, halves = c.TEMPLATES
        self.assertEqual(c.personalize(self.profile())[0], full)
        self.assertEqual(c.personalize(self.profile(days_per_week=4))[0], halves)
        self.assertEqual(c.personalize(self.profile(days_per_week=6))[0], split)
        name, items, reasons = c.personalize(self.profile(days_per_week=6, experience="new", minutes=30, limitation=True))
        self.assertEqual(name, halves)
        self.assertEqual(max(i["sets"] for i in items), 2)
        self.assertEqual(max(sum(i["day"] == d for i in items) for d in c.days(items)), 4)
        self.assertIn("profissional", " ".join(reasons))
        self.assertEqual(c.personalize(self.profile(goal="strength"))[1][0]["reps"], "5-8")
        self.assertEqual(c.personalize(self.profile(goal="strength", experience="new"))[1][0]["reps"], "8-12")
        self.assertEqual(c.TEMPLATES[full][0]["sets"], 3)  # o modelo original não muda

    def test_interview_shapes_the_plan_and_the_tips(self):
        c = self.coach
        back = self.profile(experience="returning", months_off=3, goal="fat_loss", pain_areas=["Joelho"], cardio=["Bicicleta"])
        _, items, reasons = c.personalize(back)
        self.assertFalse([i for i in items if c.hurts(i["exercise"], back)])
        self.assertIn("perder peso", " ".join(reasons))
        tips = dict(c.how_to_train(back))
        self.assertIn("3 meses", tips["Primeiras 2 semanas"])
        self.assertIn("bicicleta", tips["Bicicleta ou esteira"])
        self.assertNotIn("Primeiras 2 semanas", dict(c.how_to_train(self.profile())))
        for area in c.PAIN_AREAS:
            for days in (3, 4, 6):
                self.assertTrue(c.personalize(self.profile(pain_areas=[area], days_per_week=days))[1])
        self.assertTrue(c.personalize(self.profile(pain_areas=list(c.PAIN_AREAS)))[1])

    def test_workout_summary_finds_load_records(self):
        entries = [{"exercise": "Supino", "reps": 10, "loadKg": 30}, {"exercise": "Remada", "reps": 10, "loadKg": 20}]
        result = self.coach.workout_summary(entries, self.workouts(3, load=25), TODAY)
        self.assertEqual(result, {"exercises": 2, "sets": 2, "volume": 500, "records": ["Supino"]})

    def week(self, workouts, cardio=(), plan=True):
        items = [{"day": day, "exercise": "Supino", "sets": 3, "reps": "8-12"} for day in "ABC"] if plan else []
        return self.coach.week_summary(workouts, list(cardio), items, TODAY)

    def test_week_summary_without_data(self):
        now, before = self.week([])
        self.assertEqual(now, "Nesta semana: 0 de 3 treinos da ficha e 0 minutos de cardio.")
        self.assertIsNone(before)

    def test_week_summary_with_only_this_week(self):
        now, before = self.week(self.workouts(0, 2), [{"date": TODAY.isoformat(), "minutes": 25}])  # 30/12 é quarta
        self.assertEqual(now, "Nesta semana: 2 de 3 treinos da ficha e 25 minutos de cardio.")
        self.assertIsNone(before)

    def test_week_summary_compares_with_the_week_before(self):
        workouts = self.workouts(0, load=30) + self.workouts(3, 5, load=25) + self.workouts(10, load=20)
        cardio = [{"date": (TODAY - timedelta(days=3)).isoformat(), "minutes": 40}]
        now, before = self.week(workouts, cardio)
        self.assertEqual(now, "Nesta semana: 1 de 3 treinos da ficha, 0 minutos de cardio e 1 recorde de carga (Supino).")
        self.assertEqual(before, "Na semana passada, inteira: 2 treinos, 40 minutos de cardio e 1 recorde de carga.")

    def test_week_summary_does_not_charge_beyond_the_plan(self):
        rows = self.workouts(0, 1, 2) + [w | {"id": "x"} for w in self.workouts(1)]
        self.assertTrue(self.week(rows)[0].startswith("Nesta semana: 3 treinos, a ficha completa,"))
        self.assertTrue(self.week(rows, plan=False)[0].startswith("Nesta semana: 3 treinos e"))

    def test_cardio_week_counts_seven_days(self):
        rows = [{"date": (TODAY - timedelta(days=n)).isoformat(), "minutes": 30} for n in (0, 6, 7)]
        self.assertIn("60 minutos", self.coach.cardio_week(rows, TODAY))

    def test_body_fat_estimate(self):
        man = {"waist_cm": 88, "neck_cm": 39, "hip_cm": None}
        self.assertAlmostEqual(self.coach.body_fat(self.profile(), man), 18.4, delta=0.2)
        woman = {"waist_cm": 75, "neck_cm": 33, "hip_cm": 98}
        self.assertAlmostEqual(self.coach.body_fat(self.profile(sex="female", height_cm=165), woman), 28.4, delta=0.1)
        self.assertIsNone(self.coach.body_fat(self.profile(sex="female"), man))
        self.assertIsNone(self.coach.body_fat(self.profile(sex=None), man))
        self.assertIsNone(self.coach.body_fat(None, man))
        self.assertIsNone(self.coach.body_fat(self.profile(), {"waist_cm": 39, "neck_cm": 39}))

    def verdict(self, started, workouts, checkins=(), items=1):
        plan = {"started_at": (TODAY - timedelta(days=started)).isoformat(), "used_at": TODAY.isoformat(),
                "items": [{"day": str(n), "exercise": "Supino", "sets": 3, "reps": "8-12"} for n in range(items)]}
        return self.coach.should_change(plan, workouts, list(checkins), None, TODAY)

    def growing(self, *ago):
        return [w for n in ago for w in self.workouts(n, load=60 - n / 2)]

    def test_should_change_explains_why(self):
        self.assertEqual(self.verdict(10, self.growing(1, 4))["title"], "Ainda não é hora")
        self.assertEqual(self.verdict(60, self.growing(*range(1, 50, 3)))["title"], "Não, continue nela")
        self.assertEqual(self.verdict(60, self.workouts(*range(1, 50, 3)))["answer"], "yes")
        self.assertEqual(self.verdict(130, self.growing(*range(1, 100, 4)))["title"], "Pode trocar, se quiser")
        pain = [{"date": TODAY.isoformat(), "pain": True, "feeling": 3}]
        self.assertEqual(self.verdict(60, self.workouts(*range(1, 50, 3)), pain)["answer"], "adjust")
        self.assertIn("corpo inteiro", self.verdict(40, self.growing(3, 10, 17, 24), items=6)["action"])

    def growth(self, started=28, trained=(1, 4, 8, 11, 15, 18), checkins=(), experience="returning", sets=2):
        plan = {"started_at": (TODAY - timedelta(days=started)).isoformat(), "used_at": TODAY.isoformat(), "items": [
            {"day": "A", "exercise": "Leg press", "sets": sets, "reps": "8-12"},
            {"day": "A", "exercise": "Rosca direta", "sets": 2, "reps": "10-15"},
            {"day": "B", "exercise": "Remada baixa", "sets": sets, "reps": "8-12"}]}
        return self.coach.grow_plan(plan, self.workouts(*trained), list(checkins), self.profile(experience=experience), TODAY)

    def day_rows(self, *ago, **values):
        return [{"date": (TODAY - timedelta(days=n)).isoformat(), "pain": False, "feeling": 3} | values for n in ago]

    def test_plan_waits_for_three_weeks_and_six_workouts(self):
        self.assertEqual(self.growth(started=20)["answer"], "early")
        self.assertEqual(self.growth(trained=(1, 4, 8, 11, 15))["answer"], "early")
        self.assertEqual(self.growth(started=21)["answer"], "yes")
        self.assertEqual(self.growth(started=70, trained=(30, 33, 36, 40, 43, 46))["answer"], "early")

    def test_plan_grows_only_the_main_exercises(self):
        result = self.growth()
        self.assertEqual([item["sets"] for item in result["items"]], [3, 2, 3])
        self.assertEqual(result["exercises"], ["Leg press", "Remada baixa"])
        self.assertIn("6 treinos", result["reason"])

    def test_plan_does_not_grow_with_pain(self):
        for row in ({"pain": True}, {"alert": True}, {"pain_areas": ["Joelho"]}):
            result = self.growth(checkins=self.day_rows(6, **row))
            self.assertEqual((result["answer"], result["items"]), ("pain", None))
        self.assertEqual(self.growth(checkins=self.day_rows(7, pain=True))["answer"], "yes")

    def test_plan_does_not_grow_when_tired(self):
        self.assertEqual(self.growth(checkins=self.day_rows(0, 2, 6, feeling=2))["answer"], "tired")
        self.assertEqual(self.growth(checkins=self.day_rows(0, 2, 7, feeling=2))["answer"], "yes")

    def test_nothing_to_grow(self):
        self.assertIsNone(self.growth(sets=3))
        self.assertIsNone(self.growth(experience="regular"))

    def test_measures_point_to_diet_not_to_the_plan(self):
        def rows(first, last, days=20):
            return [{"date": TODAY.isoformat(), "waist_cm": last, "weight_kg": 82},
                    {"date": (TODAY - timedelta(days=days)).isoformat(), "waist_cm": first, "weight_kg": 80}]
        read = self.coach.measures_reading
        self.assertIn("diminuiu 2 cm", read(rows(90, 88), TODAY))
        self.assertIn("alimentação", read(rows(88, 90), TODAY))
        self.assertIn("estável", read(rows(88, 88.5), TODAY))
        self.assertIsNone(read(rows(88, 90, days=5), TODAY))

    def test_the_day_adapts_to_how_the_person_is(self):
        c = self.coach
        items = c.TEMPLATES["Superior e inferior · 4 dias"]
        def day(name="Inferior 1", **checkin):
            return c.adapt_day(items, name, {"feeling": 4, "sleep_hours": None, "pain_areas": []} | checkin)
        self.assertEqual((day()["title"], len(day()["items"])), ("Treino completo", 4))
        self.assertEqual(day(feeling=2)["title"], "Treino mais leve")
        self.assertEqual(day(sleep_hours=4.5)["title"], "Treino mais leve")
        self.assertEqual((day(feeling=1)["title"], len(day(feeling=1)["items"])), ("Treino curto ou descanso", 3))
        knee = day(pain_areas=["Joelho"])
        self.assertEqual((knee["title"], knee["skipped"]), ("Treino adaptado", ["Agachamento livre", "Cadeira extensora"]))
        self.assertEqual(day("Superior 1", pain_areas=["Joelho"])["title"], "Treino completo")
        self.assertEqual(day(pain_areas=["Joelho", "Lombar", "Tornozelo ou pé"])["title"], "Melhor outro treino")
        self.assertEqual((day(alert=True)["title"], day(alert=True)["items"]), ("Hoje não treine", []))
        self.assertIn("192", day(alert=True)["text"])

    def test_pain_changes_the_day_only_when_it_matters(self):
        c = self.coach
        items = c.TEMPLATES["Superior e inferior · 4 dias"]
        pick = lambda areas: c.best_day(items, "Inferior 1", {"pain_areas": areas})  # noqa: E731
        self.assertEqual(pick([]), "Inferior 1")
        self.assertEqual(pick(["Joelho"]), "Superior 2")
        self.assertEqual(pick(["Ombro"]), "Inferior 1")

    def test_youtube_links_become_the_short_form(self):
        good = "https://youtu.be/abc_DEF-123"
        for link in ("https://www.youtube.com/watch?v=abc_DEF-123", "https://www.youtube.com/watch?app=desktop&v=abc_DEF-123&t=42s",
                     "https://youtu.be/abc_DEF-123?si=xyz", "  m.youtube.com/watch?v=abc_DEF-123 ", "http://youtube.com/shorts/abc_DEF-123?feature=share",
                     "https://www.youtube.com/embed/abc_DEF-123", "https://www.youtube.com/live/abc_DEF-123", "https://music.youtube.com/watch?v=abc_DEF-123"):
            self.assertEqual(self.coach.youtube(link), good, link)
        for link in ("", "abc_DEF-123", "https://vimeo.com/12345678901", "https://youtube.com.golpe.net/watch?v=abc_DEF-123",
                     "https://golpe.net/youtu.be/abc_DEF-123", "https://www.youtube.com/@canal", "https://www.youtube.com/watch?v=curto",
                     "https://youtu.be/abc_DEF-123xx", "https://www.youtube.com/playlist?list=PLabc", "javascript:alert(1)//youtu.be/abc_DEF-123",
                     "https://youtu.be@golpe.net/abc_DEF-123", "https://[youtu.be/abc_DEF-123"):
            with self.assertRaisesRegex(ValueError, "YouTube", msg=link):
                self.coach.youtube(link)

    def test_video_form_explains_what_is_wrong(self):
        library, link = [{"name": "Rosca", "muscle": "Bíceps", "url": "https://youtu.be/abc_DEF-123"}], "https://youtu.be/abc_DEF-124"
        self.assertEqual(self.coach.clean_video(" Leg press ", " Pernas ", link, library), {"name": "Leg press", "muscle": "Pernas", "url": link})
        for name, muscle, text in (("", "Pernas", "nome"), ("x" * 101, "Pernas", "nome"), ("Leg", "", "grupo"), ("rosca", "Bíceps", "Já existe")):
            with self.assertRaisesRegex(ValueError, text):
                self.coach.clean_video(name, muscle, link, library)
        self.assertEqual(self.coach.clean_video("rosca", "Bíceps", link, library, old="Rosca")["name"], "rosca")

    def food(self, weight=80, **changes):
        checkins = [{"date": TODAY.isoformat(), "weight_kg": weight}] if weight else []
        return dict(self.coach.food_guide(self.profile(birth_year=1986, diet="improve", **changes), checkins, TODAY))

    def test_basal_rate_is_explained_as_an_estimate(self):
        text = self.food()["Taxa metabólica basal"]  # 10*80 + 6,25*175 - 5*40 + 5 = 1699
        self.assertIn("1.700 kcal", text)
        self.assertIn("2.350 e 2.650", text)
        self.assertIn("não é meta", text)
        self.assertIn("1.550 kcal", self.food(sex="female")["Taxa metabólica basal"])
        self.assertIn("nutricionista", self.food()["Nutricionista"])
        self.assertIn("médico", self.food(limitation=True)["Nutricionista"])

    def test_basal_rate_says_what_is_missing(self):
        text = self.food(weight=None, sex=None)["Taxa metabólica basal"]
        self.assertIn("peso", text)
        self.assertIn("sexo", text)
        self.assertNotIn("kcal", text)

    def test_no_calories_for_who_is_underweight(self):
        text = " ".join(self.food(weight=50, goal="fat_loss").values())
        self.assertNotIn("kcal", text)
        alerts = self.coach.health_alerts(self.profile(goal="fat_loss"), [{"date": "2026-12-30", "weight_kg": 50}])
        self.assertIn("abaixo", " ".join(alerts))

    def test_medical_condition_asks_for_a_doctor(self):
        self.assertEqual(self.coach.health_alerts(self.profile(), []), [])
        self.assertIn("médico", self.coach.health_alerts(self.profile(limitation=True), [])[0])

    def test_every_goal_makes_a_plan_and_explains_the_food(self):
        for goal in self.coach.GOALS:
            self.assertTrue(self.coach.personalize(self.profile(goal=goal))[1])
            self.assertTrue(self.food(goal=goal)["Seu objetivo"])

    def test_automatic_videos_never_replace_the_own_ones(self):
        own = [{"name": "Leg Press", "muscle": "Pernas", "url": "https://youtu.be/abc_DEF-123"}]
        ready = [{"name": "Leg press", "muscle": "Coxas", "url": "https://youtu.be/abc_DEF-124"},
                 {"name": "Supra", "muscle": "Abdômen e core", "url": "https://youtu.be/abc_DEF-125"}]
        self.assertEqual(self.coach.all_videos(own, ready, None), [own[0], ready[1]])
        self.assertEqual(self.coach.all_videos(own, ready, {"auto_videos": False}), own)
        link, listed = self.coach.video("Exercício raro", [], channel=True)
        self.assertEqual((link, listed), ("https://www.youtube.com/@LeandroTwin/search?query=Exerc%C3%ADcio+raro", False))

    def test_library_is_used_by_exact_name_and_equivalent(self):
        c = self.coach
        library = [{"name": "Leg Press", "muscle": "Coxas", "url": "https://youtu.be/aaaaaaaaaaa"},
                   {"name": "Hand Grip", "muscle": "Antebraço", "url": "https://youtu.be/bbbbbbbbbbb"}]
        self.assertEqual(c.video("Leg press", library), (library[0]["url"], True))
        self.assertEqual(c.video("Hand Grip", library), (library[1]["url"], True))
        self.assertFalse(c.video("Remada máquina", library)[1])
        self.assertTrue(c.hurts("Hand Grip", {"pain_areas": ["Cotovelo ou punho"]}, library))
        self.assertLessEqual(set(c.VIDEO_NAMES), set(c.CATALOG))
        groups = set(c.GROUPS)
        self.assertTrue(all(areas & groups for areas in c.PAIN_AREAS.values()))

    def test_ai_summary_has_only_the_last_four_weeks(self):
        text = self.coach.ai_summary(self.workouts(1, 40), [], None, TODAY)
        self.assertEqual(len(json.loads(text.rsplit("\n\n", 1)[1])["treinos"]), 1)

    def test_videos_match_the_phone(self):
        source = (ROOT / "academia_offline" / "core.js").read_text(encoding="utf-8")
        for name, link in self.coach.VIDEOS.items():
            self.assertIn(f'"{name}": "{link}"', source)


if __name__ == "__main__":
    unittest.main()
