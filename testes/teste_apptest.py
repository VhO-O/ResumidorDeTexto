import os
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "streamlit_chatbot.py"
AI_TEXT = (
    "Energia energia avança. Energia limpa cresce. "
    "Energia limpa inspira. Comunidade muda. "
    "Novas usinas serão construídas."
)
AI_RESPONSE = {
    "word_frequencies": [
        {"word": "energia", "count": 4},
        {"word": "avança", "count": 1},
        {"word": "limpa", "count": 2},
        {"word": "cresce", "count": 1},
        {"word": "inspira", "count": 1},
        {"word": "comunidade", "count": 1},
        {"word": "muda", "count": 1},
        {"word": "novas", "count": 1},
        {"word": "usinas", "count": 1},
        {"word": "serão", "count": 1},
        {"word": "construídas", "count": 1},
    ],
    "sentence_analysis": [
        {"sentence_id": "S001", "text": "Energia energia avança.", "score": 9},
        {"sentence_id": "S002", "text": "Energia limpa cresce.", "score": 7},
        {"sentence_id": "S003", "text": "Energia limpa inspira.", "score": 7},
        {"sentence_id": "S004", "text": "Comunidade muda.", "score": 2},
        {"sentence_id": "S005", "text": "Novas usinas serão construídas.", "score": 4},
    ],
    "selected_sentence_ids": ["S001", "S002", "S003", "S005"],
}


class FakeInteractions:
    def __init__(self, output_text="As frases escolhidas tiveram maiores pontuações."):
        self.output_text = output_text
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(output_text=self.output_text)


class ResumidorAppTests(unittest.TestCase):
    def test_app_starts_with_text_upload_without_calling_gemini(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            app = AppTest.from_file(str(APP)).run()

        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, "Resumidor Automático de Textos")
        self.assertEqual(app.file_uploader[0].label, "Arquivo TXT")
        self.assertEqual(len(app.chat_input), 0)

    def test_uploaded_text_shows_four_sentence_summary_and_explanation(self):
        fake_client = SimpleNamespace(interactions=FakeInteractions())
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch("google.genai.Client", return_value=fake_client),
        ):
            app = AppTest.from_file(str(APP)).run()
            self.assertEqual(len(app.file_uploader), 1)
            app.file_uploader[0].set_value(
                (
                    "artigo.txt",
                    (
                        "Energia cresce. Energia solar avança. A economia muda. "
                        "Energia limpa ajuda. Comunidade prospera."
                    ).encode("utf-8"),
                    "text/plain",
                )
            )
            app.run()
            app.button[0].click().run()

        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "5")
        self.assertEqual(app.metric[1].value, "4")
        self.assertIn("Explicação do Gemini", [item.value for item in app.subheader])

    def test_mode_switch_offers_code_and_ai(self):
        app = AppTest.from_file(str(APP)).run()

        self.assertEqual(app.toggle[0].label, "Modo IA (desativado = Código)")
        self.assertFalse(app.toggle[0].value)

    def test_ai_mode_displays_gemini_selected_sentences_and_scores(self):
        fake_client = SimpleNamespace(
            interactions=FakeInteractions(json.dumps(AI_RESPONSE))
        )
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch("google.genai.Client", return_value=fake_client),
            patch("resumidor.summarize_text") as code_summarizer,
        ):
            app = AppTest.from_file(str(APP)).run()
            app.toggle[0].set_value(True).run()
            app.file_uploader[0].set_value(
                ("artigo.txt", AI_TEXT.encode("utf-8"), "text/plain")
            )
            app.run()
            app.button[0].click().run()

        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "5")
        self.assertEqual(app.metric[1].value, "4")
        displayed = "\n".join(element.value for element in app.markdown)
        displayed += "\n" + "\n".join(element.value for element in app.caption)
        self.assertIn("Energia energia avança.", displayed)
        self.assertIn("Energia limpa cresce.", displayed)
        self.assertIn("Energia limpa inspira.", displayed)
        self.assertIn("Novas usinas serão construídas.", displayed)
        self.assertIn("Pontuação: 9", displayed)
        self.assertIn("energia: 4", displayed)
        self.assertIn("O programa separa e identifica as frases; a IA calcula", displayed)
        self.assertEqual(len(fake_client.interactions.calls), 1)
        code_summarizer.assert_not_called()

    def test_ai_api_error_shows_error_without_falling_back_to_code(self):
        class BrokenInteractions:
            def create(self, **kwargs):
                raise RuntimeError("API indisponível")

        fake_client = SimpleNamespace(interactions=BrokenInteractions())
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch("google.genai.Client", return_value=fake_client),
            patch(
                "resumidor.summarize_text",
                side_effect=AssertionError("modo Código não deve rodar"),
            ),
        ):
            app = AppTest.from_file(str(APP)).run()
            app.toggle[0].set_value(True).run()
            app.file_uploader[0].set_value(
                ("artigo.txt", AI_TEXT.encode("utf-8"), "text/plain")
            )
            app.run()
            app.button[0].click().run()

        self.assertFalse(app.exception)
        self.assertIn("Não foi possível gerar o resumo com a IA", app.error[0].value)
        self.assertEqual(len(app.metric), 0)
        self.assertNotIn("Resumo", [item.value for item in app.subheader])

    def test_ai_mode_without_api_key_shows_error_without_summary(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            app = AppTest.from_file(str(APP)).run()
            app.toggle[0].set_value(True).run()
            app.file_uploader[0].set_value(
                ("artigo.txt", AI_TEXT.encode("utf-8"), "text/plain")
            )
            app.run()
            app.button[0].click().run()

        self.assertFalse(app.exception)
        self.assertIn("GEMINI_API_KEY", app.error[0].value)
        self.assertEqual(len(app.metric), 0)
        self.assertNotIn("Resumo", [item.value for item in app.subheader])


if __name__ == "__main__":
    unittest.main()
