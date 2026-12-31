import importlib.util
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "streamlit não instalado")
class IATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "streamlit_nuvem"))
        import ia
        cls.ia = ia

    @classmethod
    def tearDownClass(cls):
        sys.path.remove(str(ROOT / "streamlit_nuvem"))

    def reply(self, answer, status=200):
        text = answer if isinstance(answer, str) else json.dumps(answer)
        return Mock(status_code=status, ok=status < 400, text=text,
                    json=lambda: {"candidates": [{"content": {"parts": [{"text": text}]}}]})

    def understand(self, text, *replies):
        with patch.object(self.ia.requests, "post", side_effect=replies) as post:
            result = self.ia.understand(text, "chave-de-teste")
        self.post = post
        return result

    def test_answer_becomes_the_same_fields_as_the_buttons(self):
        result = self.understand("dormi 4 horas e o ombro dói", self.reply(
            {"feeling": 2, "sleep_hours": 4, "pain_areas": ["Ombro"], "other_pain": False, "alert": False}))
        self.assertEqual(result, {"feeling": 2, "sleep_hours": 4.0, "pain_areas": ["Ombro"], "alert": False, "pain": True, "activities": []})
        self.assertNotIn("chave-de-teste", json.dumps(self.post.call_args.kwargs["json"]))

    def test_invalid_values_are_dropped(self):
        result = self.understand("ok", self.reply(
            {"feeling": 99, "sleep_hours": 80, "pain_areas": ["Alma", {}, "Joelho"], "alert": "sim", "treino": "corra 40 km"}))
        self.assertEqual(result, {"feeling": None, "sleep_hours": None, "pain_areas": ["Joelho"], "alert": False, "pain": True, "activities": []})
        self.assertIsNone(self.understand("ok", self.reply("[1] {\"feeling\": true}"))["feeling"])

    def test_activities_need_a_known_kind_and_minutes(self):
        rows = [{"kind": "Bicicleta", "minutes": 30}, {"kind": "Voar", "minutes": 30}, {"kind": "Esteira", "minutes": 0}, "x", {"kind": []}]
        self.assertEqual(self.understand("fiz bicicleta", self.reply({"activities": rows}))["activities"], rows[:1])

    def interview(self, text, answer):
        with patch.object(self.ia.requests, "post", return_value=self.reply(answer)):
            return self.ia.interview(text, "chave-de-teste")

    def test_interview_fills_the_profile_and_shows_what_is_missing(self):
        result = self.interview("fiquei 3 meses parado, quero perder peso", {
            "experience": None, "months_off": 3, "goal": "fat_loss", "days_per_week": None, "minutes": None,
            "pain_areas": ["Joelho"], "limitation": False, "cardio": ["Bicicleta", "Voar"], "age": 40, "weight_kg": 82.4, "height_cm": 9,
            "diet": "ótima"})
        self.assertEqual(result, {"age": 40, "weight_kg": 82.4, "height_cm": None, "waist_cm": None, "neck_cm": None, "diet": None,
                                  "experience": "returning", "months_off": 3, "goal": "fat_loss", "days_per_week": None, "minutes": None,
                                  "pain_areas": ["Joelho"], "limitation": False, "cardio": ["Bicicleta"], "alert": False})

    def test_voice_sends_audio_and_returns_what_was_heard(self):
        with patch.object(self.ia.requests, "post", return_value=self.reply(
                {"transcript": " sinto dor no peito ", "months_off": 3, "goal": "fat_loss"})) as post:
            result = self.ia.interview(b"RIFFteste", "chave-de-teste")
        self.assertEqual((result["transcript"], result["experience"]), ("sinto dor no peito", "returning"))
        self.assertTrue(result["alert"])  # o alerta local também vale para a fala
        part = post.call_args.kwargs["json"]["contents"][0]["parts"][1]["inlineData"]
        self.assertEqual(part, {"mimeType": "audio/wav", "data": "UklGRnRlc3Rl"})
        with self.assertRaisesRegex(self.ia.IAError, "Não ouvi"):
            self.understand(b"RIFF", self.reply({"transcript": "", "feeling": 4}))
        with self.assertRaisesRegex(self.ia.IAError, "longa"):
            self.ia.understand(b"x" * (self.ia.MAX_AUDIO + 1), "chave-de-teste")

    def test_interview_drops_invalid_values(self):
        result = self.interview("tenho dor no peito", {"experience": ["x"], "goal": "voar", "days_per_week": 9, "minutes": -5, "months_off": "3"})
        self.assertEqual((result["experience"], result["goal"], result["days_per_week"], result["minutes"], result["months_off"]),
                         (None, None, 6, None, None))
        self.assertTrue(result["alert"] and result["limitation"])

    def test_key_is_checked_without_sending_personal_data(self):
        good = "chave-de-teste-inventada-123"
        with patch.object(self.ia.requests, "get", return_value=self.reply({})) as get:
            self.ia.check_key(good)
        self.assertNotIn(good, get.call_args.args[0])  # nunca no endereço, que fica em registros
        self.assertEqual(get.call_args.kwargs["headers"], {"x-goog-api-key": good})
        with patch.object(self.ia.requests, "get", return_value=self.reply({}, 400)), self.assertRaisesRegex(self.ia.IAError, "recusou"):
            self.ia.check_key(good)
        for bad in ("", "curta", "tem espaço no meio da chave toda", "x" * 20 + ";"):
            with patch.object(self.ia.requests, "get") as get, self.assertRaisesRegex(self.ia.IAError, "não parece"):
                self.ia.check_key(bad)
            self.assertFalse(get.called)

    def test_warning_signs_do_not_depend_on_the_ai(self):
        calm = {"feeling": 4, "sleep_hours": None, "pain_areas": [], "other_pain": False, "alert": False}
        self.assertTrue(self.understand("estou com dor no peito", self.reply(calm))["alert"])
        self.assertTrue(self.understand("quase desmaiei ontem", self.reply("sem json"))["alert"])
        self.assertFalse(self.understand("sem dor no peito, tudo bem", self.reply(calm))["alert"])
        self.assertFalse(self.understand("peito dolorido do supino", self.reply(calm))["alert"])

    def test_failures_have_clear_messages(self):
        for status, message in ((429, "limite"), (403, "chave"), (404, "modelo"), (500, "botões")):
            with self.assertRaisesRegex(self.ia.IAError, message):
                self.understand("ok", self.reply("{}", status))
        with self.assertRaisesRegex(self.ia.IAError, "não entendeu"):
            self.understand("ok", self.reply("não sei"))
        with self.assertRaises(self.ia.IAError):
            self.understand("  ")

    def test_retries_without_structured_format(self):
        self.understand("ok", self.reply("campo desconhecido", 400), self.reply({"feeling": 4}))
        self.assertNotIn("responseFormat", self.post.call_args.kwargs["json"]["generationConfig"])


if __name__ == "__main__":
    unittest.main()
