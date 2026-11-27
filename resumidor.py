"""Resumo extrativo por frequência de palavras."""

from collections import Counter
from dataclasses import dataclass
import re


PORTUGUESE_STOPWORDS = frozenset(
    "a ao aos aquela aquelas aquele aqueles aquilo as até com como da das de "
    "dela delas dele deles depois do dos e ela elas ele eles em entre era essa "
    "essas esse esses esta estas este estes eu foi foram há isso isto já lhe "
    "mais mas me mesmo meu meus minha minhas muito na nas nem nenhum nessa "
    "nesse nesta neste no nos nós nossa nossas nosso nossos num numa o os ou "
    "outra outras outro outros para pela pelas pelo pelos por qual quando que "
    "quem se sem ser seu seus sua suas também te tem tendo ter teu teus toda "
    "todas todo todos tu tua tuas um uma umas uns você vocês não nao há é está estão são"
    .split()
)

_WORD_PATTERN = re.compile(r"[^\W\d_]+", re.UNICODE)
_SENTENCE_BOUNDARY_PATTERN = re.compile(r"([.!?]+[\"'”’»)]*\s+)")
_ABBREVIATION_PATTERN = re.compile(r"\b(?:sr|sra|dr|dra|prof|profa)\.\s+", re.IGNORECASE)
_PROTECTED_PERIOD = "\ue000"


@dataclass(frozen=True)
class ScoredSentence:
    index: int
    text: str
    score: int


@dataclass(frozen=True)
class SummaryResult:
    original_sentences: list[str]
    word_frequencies: dict[str, int]
    sentence_scores: list[ScoredSentence]
    selected_sentences: list[ScoredSentence]


def decode_uploaded_text(file_bytes: bytes) -> str:
    """Decode an uploaded text file as UTF-8, accepting an optional BOM."""
    return file_bytes.decode("utf-8-sig")


def split_sentences(text: str) -> list[str]:
    """Split at sentence-ending punctuation while preserving source text and wraps."""
    if not text or not text.strip():
        return []

    protected = _ABBREVIATION_PATTERN.sub(
        lambda match: match.group().replace(".", _PROTECTED_PERIOD), text.strip()
    )
    pieces = _SENTENCE_BOUNDARY_PATTERN.split(protected)
    sentences = []
    for index in range(0, len(pieces), 2):
        sentence = pieces[index]
        if index + 1 < len(pieces):
            sentence += pieces[index + 1].rstrip()
        sentence = sentence.replace(_PROTECTED_PERIOD, ".").strip()
        if sentence:
            sentences.append(sentence)
    return sentences


def preprocess_sentence(sentence: str) -> list[str]:
    """Return lowercase Portuguese word tokens without punctuation/stopwords."""
    return [
        token
        for token in _WORD_PATTERN.findall(sentence.lower())
        if token not in PORTUGUESE_STOPWORDS
    ]


def summarize_text(text: str, limit: int = 4) -> SummaryResult:
    """Score sentences by corpus word frequency and return the top ``limit``."""
    sentences = split_sentences(text)
    tokenized_sentences = [preprocess_sentence(sentence) for sentence in sentences]
    frequencies = Counter(
        token for tokens in tokenized_sentences for token in tokens
    )

    scores = [
        ScoredSentence(
            index=index,
            text=sentence,
            score=sum(frequencies[token] for token in tokens),
        )
        for index, (sentence, tokens) in enumerate(zip(sentences, tokenized_sentences))
    ]

    ranked = sorted(scores, key=lambda sentence: (-sentence.score, sentence.index))
    selected_indexes = {sentence.index for sentence in ranked[: max(0, limit)]}
    selected = [sentence for sentence in scores if sentence.index in selected_indexes]

    return SummaryResult(
        original_sentences=sentences,
        word_frequencies=dict(frequencies),
        sentence_scores=scores,
        selected_sentences=selected,
    )
