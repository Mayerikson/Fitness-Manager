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
        self.assertEqual(result, {"feeling": 2, "sleep_hours": 4.0, "pain_areas": ["Ombro"], "alert": False, "pain": True})
        self.assertNotIn("chave-de-teste", json.dumps(self.post.call_args.kwargs["json"]))

    def test_invalid_values_are_dropped(self):
        result = self.understand("ok", self.reply(
            {"feeling": 99, "sleep_hours": 80, "pain_areas": ["Alma", {}, "Joelho"], "alert": "sim", "treino": "corra 40 km"}))
        self.assertEqual(result, {"feeling": 3, "sleep_hours": None, "pain_areas": ["Joelho"], "alert": False, "pain": True})
        self.assertEqual(self.understand("ok", self.reply("[1] {\"feeling\": true}"))["feeling"], 3)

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
