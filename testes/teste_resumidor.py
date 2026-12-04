import unittest
from types import SimpleNamespace

from gemini_explicador import MODEL_NAME as EXPLANATION_MODEL_NAME
from gemini_explicador import explain_result, safe_explain_result
from resumidor import (
    decode_uploaded_text,
    preprocess_sentence,
    split_sentences,
    summarize_text,
)


class SentenceSplittingTests(unittest.TestCase):
    def test_splits_sentences_and_keeps_original_text(self):
        self.assertEqual(
            split_sentences("  O céu está azul.\nA chuva passou!  "),
            ["O céu está azul.", "A chuva passou!"],
        )

    def test_does_not_split_after_common_abbreviation(self):
        self.assertEqual(
            split_sentences("O sr. Silva chegou. Depois saiu."),
            ["O sr. Silva chegou.", "Depois saiu."],
        )

    def test_empty_text_has_no_sentences(self):
        self.assertEqual(split_sentences(" \n  "), [])

    def test_keeps_wrapped_lines_in_one_sentence(self):
        self.assertEqual(
            split_sentences("A notícia apresenta uma\nnova pesquisa."),
            ["A notícia apresenta uma\nnova pesquisa."],
        )

    def test_splits_after_punctuation_inside_closing_quotes(self):
        self.assertEqual(
            split_sentences("“O resultado foi positivo.” A equipe comemorou."),
            ["“O resultado foi positivo.”", "A equipe comemorou."],
        )


class PreprocessingTests(unittest.TestCase):
    def test_lowercases_and_removes_punctuation_and_portuguese_stopwords(self):
        self.assertEqual(
            preprocess_sentence("A Maçã, e a PÊRA!"),
            ["maçã", "pêra"],
        )

    def test_decodes_utf8_text_and_removes_bom(self):
        self.assertEqual(decode_uploaded_text(b"\xef\xbb\xbfNot\xc3\xadcia."), "Notícia.")

    def test_rejects_non_utf8_text(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_uploaded_text(b"\xff\xfe\x00")

    def test_removes_common_negation_and_prepositions_as_stopwords(self):
        self.assertEqual(preprocess_sentence("Não há notícias para o público."), ["notícias", "público"])

    def test_removes_common_auxiliary_verbs_as_stopwords(self):
        self.assertEqual(
            preprocess_sentence("O texto é claro, mas está correto."),
            ["texto", "claro", "correto"],
        )


class SummaryTests(unittest.TestCase):
    def test_selects_four_highest_scoring_of_twenty_in_source_order(self):
        target_sentences = [
            "foco assuntoalfa.",
            "foco assuntobeta.",
            "foco assuntogama.",
            "foco assuntodelta.",
        ]
        other_sentences = [
            "isoladoalfa.",
            "isoladobeta.",
            "isoladogama.",
            "isoladodelta.",
            "isoladoepsilon.",
            "isoladozeta.",
            "isoladoeta.",
            "isoladoteta.",
            "isoladoiota.",
            "isoladokappa.",
            "isoladolambda.",
            "isoladomu.",
            "isoladonu.",
            "isoladoxi.",
            "isoladomicron.",
            "isoladopi.",
        ]
        text = " ".join(target_sentences + other_sentences)

        result = summarize_text(text)

        self.assertEqual(len(result.original_sentences), 20)
        self.assertEqual(
            [sentence.text for sentence in result.selected_sentences],
            [
                "foco assuntoalfa.",
                "foco assuntobeta.",
                "foco assuntogama.",
                "foco assuntodelta.",
            ],
        )

    def test_sentence_score_sums_global_frequency_for_each_token_occurrence(self):
        result = summarize_text("energia energia. energia limpa.", limit=2)

        self.assertEqual(result.word_frequencies["energia"], 3)
        self.assertEqual([sentence.score for sentence in result.sentence_scores], [6, 4])

    def test_scores_by_global_word_frequency_and_selects_top_sentences(self):
        result = summarize_text(
            "energia solar avança. energia solar cresce. energia gera valor energia.",
            limit=2,
        )

        self.assertEqual([sentence.score for sentence in result.sentence_scores], [7, 7, 10])
        self.assertEqual(
            [sentence.index for sentence in result.selected_sentences],
            [0, 2],
        )

    def test_ties_keep_source_order(self):
        result = summarize_text("alpha beta. gamma delta.", limit=1)

        self.assertEqual([sentence.index for sentence in result.selected_sentences], [0])

    def test_short_text_returns_all_available_sentences(self):
        result = summarize_text("Uma frase. Outra frase.")

        self.assertEqual(len(result.original_sentences), 2)
        self.assertEqual(
            [sentence.text for sentence in result.selected_sentences],
            ["Uma frase.", "Outra frase."],
        )

    def test_empty_text_returns_empty_result(self):
        result = summarize_text("  \n ")

        self.assertEqual(result.original_sentences, [])
        self.assertEqual(result.selected_sentences, [])


class FakeInteractions:
    def __init__(self, output_text="A frase teve maior pontuação.", error=None):
        self.output_text = output_text
        self.error = error
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(output_text=self.output_text)


class GeminiExplanationTests(unittest.TestCase):
    def test_explains_the_calculated_scores_using_the_injected_client(self):
        result = summarize_text("energia energia. energia limpa.", limit=1)
        interactions = FakeInteractions()
        client = SimpleNamespace(interactions=interactions)

        explanation = explain_result(result, client)

        self.assertEqual(explanation, "A frase teve maior pontuação.")
        self.assertEqual(len(interactions.calls), 1)
        request = interactions.calls[0]
        self.assertIn("energia energia.", request["input"])
        self.assertIn('"score": 6', request["input"])
        self.assertEqual(request["model"], EXPLANATION_MODEL_NAME)

    def test_api_error_does_not_change_the_calculated_summary(self):
        result = summarize_text("energia energia. energia limpa.", limit=1)
        selected_before_call = list(result.selected_sentences)
        client = SimpleNamespace(
            interactions=FakeInteractions(error=RuntimeError("offline"))
        )

        with self.assertRaisesRegex(RuntimeError, "offline"):
            explain_result(result, client)

        self.assertEqual(result.selected_sentences, selected_before_call)

    def test_safe_explanation_returns_none_when_gemini_fails(self):
        result = summarize_text("energia energia. energia limpa.", limit=1)
        client = SimpleNamespace(
            interactions=FakeInteractions(error=RuntimeError("offline"))
        )

        self.assertIsNone(safe_explain_result(result, client))


if __name__ == "__main__":
    unittest.main()
