import os

import streamlit as st
from dotenv import load_dotenv
from google import genai

from gemini_explicador import safe_explain_result
from resumidor import decode_uploaded_text, summarize_text


load_dotenv()

st.set_page_config(page_title="Resumidor Automático de Textos", page_icon="📄")
st.title("Resumidor Automático de Textos")
st.write(
    "Envie um artigo ou notícia em TXT. O resumo será formado pelas quatro "
    "frases com maior pontuação de frequência."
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

    result = summarize_text(text)
    if not result.original_sentences:
        st.error("Não foi possível identificar frases no arquivo.")
        st.stop()

    st.subheader("Resumo")
    for sentence in result.selected_sentences:
        st.write(sentence.text)
        st.caption(f"Pontuação de frequência: {sentence.score}")

    original_count = len(result.original_sentences)
    summary_count = len(result.selected_sentences)
    first_metric, second_metric = st.columns(2)
    first_metric.metric("Frases no texto original", original_count)
    second_metric.metric("Frases no resumo", summary_count)

    with st.expander("Pontuação de todas as frases"):
        for sentence in result.sentence_scores:
            st.write(f"{sentence.index + 1}. [{sentence.score}] {sentence.text}")

    with st.expander("Frequência das palavras"):
        frequent_words = sorted(
            result.word_frequencies.items(), key=lambda item: (-item[1], item[0])
        )
        if frequent_words:
            st.write(" · ".join(f"{word}: {count}" for word, count in frequent_words[:20]))
        else:
            st.info("Nenhuma palavra relevante restou após remover as stopwords.")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        st.warning(
            "Resumo calculado. Configure GEMINI_API_KEY para receber a explicação do Gemini."
        )
    else:
        with st.spinner("Gemini está explicando as pontuações calculadas..."):
            try:
                client = genai.Client(api_key=api_key)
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
