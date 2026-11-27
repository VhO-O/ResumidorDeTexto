import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "streamlit_chatbot.py"


class FakeInteractions:
    def create(self, **kwargs):
        return SimpleNamespace(output_text="As frases escolhidas tiveram maiores pontuações.")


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


if __name__ == "__main__":
    unittest.main()
