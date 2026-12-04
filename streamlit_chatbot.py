import os

import streamlit as st
from dotenv import load_dotenv
from google import genai

from gemini_explicador import safe_explain_result
from gemini_resumidor import summarize_with_gemini
from resumidor import decode_uploaded_text, summarize_text


load_dotenv()

st.set_page_config(page_title="Resumidor Automático de Textos", page_icon="📄")
st.title("Resumidor Automático de Textos")
st.write(
    "Envie um artigo ou notícia em TXT e escolha quem fará o cálculo e a "
    "seleção das frases."
)

use_ai = st.toggle(
    "Modo IA (desativado = Código)",
    value=False,
    help=(
        "Ativado: o programa separa as frases; o Gemini faz o pré-processamento "
        "das palavras, calcula frequências e pontuações e seleciona as frases. "
        "Desativado: o código calcula as frequências localmente."
    ),
)

uploaded_file = st.file_uploader("Arquivo TXT", type=["txt"])

if uploaded_file is not None and st.button("Gerar resumo"):
    try:
        text = decode_uploaded_text(uploaded_file.getvalue())
    except UnicodeDecodeError:
        st.error("Não foi possível ler o arquivo. Salve-o como texto UTF-8 e tente novamente.")
        st.stop()

    if not text.strip():
        st.error("O arquivo está vazio. Envie um TXT com um artigo ou notícia.")
        st.stop()

    explanation = None
    if not use_ai:
        result = summarize_text(text)
        original_count = len(result.original_sentences)
        summary_sentences = result.selected_sentences
        sentence_analysis = result.sentence_scores
        frequencies = result.word_frequencies
    else:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            st.error("GEMINI_API_KEY não está configurada; o modo IA não pode gerar o resumo.")
            st.stop()

        try:
            client = genai.Client(api_key=api_key)
            result = summarize_with_gemini(text, client)
        except Exception as error:
            st.error(f"Não foi possível gerar o resumo com a IA: {error}")
            st.stop()

        original_count = result.original_sentence_count
        summary_sentences = result.selected_sentences
        sentence_analysis = result.sentence_analysis
        frequencies = result.word_frequencies

    if not original_count or not summary_sentences:
        st.error("Não foi possível identificar frases no arquivo.")
        st.stop()

    if use_ai:
        st.caption(
            "O programa separa e identifica as frases; a IA calcula as frequências, "
            "pontua cada frase e escolhe as quatro do resumo."
        )

    st.subheader("Resumo")
    for sentence in summary_sentences:
        st.write(sentence.text)
        st.caption(f"Pontuação: {sentence.score}")

    summary_count = len(summary_sentences)
    first_metric, second_metric = st.columns(2)
    first_metric.metric("Frases no texto original", original_count)
    second_metric.metric("Frases no resumo", summary_count)

    with st.expander("Pontuação de todas as frases"):
        for sentence in sentence_analysis:
            st.write(f"{sentence.index}. [{sentence.score}] {sentence.text}")

    with st.expander("Frequência das palavras"):
        if isinstance(frequencies, dict):
            frequency_items = frequencies.items()
        else:
            frequency_items = ((item.word, item.count) for item in frequencies)
        frequent_words = sorted(
            frequency_items, key=lambda item: (-item[1], item[0])
        )
        if frequent_words:
            st.write(" · ".join(f"{word}: {count}" for word, count in frequent_words[:20]))
        else:
            st.info("Nenhuma palavra relevante restou após remover as stopwords.")

    if not use_ai:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            st.warning(
                "Resumo calculado. Configure GEMINI_API_KEY para receber a explicação do Gemini."
            )
        else:
            try:
                client = genai.Client(api_key=api_key)
                with st.spinner("Gemini está explicando as pontuações calculadas..."):
                    explanation = safe_explain_result(result, client)
            except Exception:
                explanation = None

            if explanation:
                st.subheader("Explicação do Gemini")
                st.write(explanation)
            else:
                st.warning(
                    "O resumo foi calculado, mas não foi possível obter a explicação do Gemini."
                )
