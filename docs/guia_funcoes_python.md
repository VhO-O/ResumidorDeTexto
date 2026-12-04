# Guia das funções Python do projeto

Este guia explica os arquivos Python do resumidor e dos testes. Ele pode ser
usado para apresentar como o app recebe um TXT, calcula ou solicita o resumo à
IA, confere a resposta e mostra os resultados.

## Visão geral do fluxo

1. `streamlit_chatbot.py` monta a página, recebe o arquivo e encaminha o texto
   para o modo escolhido.
2. No modo **Código**, `resumidor.py` divide o texto, prepara as palavras,
   calcula frequências e pontuações localmente e seleciona as frases.
3. No modo **IA**, `gemini_resumidor.py` divide as frases e lhes atribui IDs;
   o Gemini faz a análise das palavras, as frequências, as pontuações e a
   seleção. O app valida a resposta e converte os IDs para as posições das
   frases originais.
4. A interface apresenta o resumo, as pontuações e as frequências. No modo
   Código, o Gemini pode explicar as pontuações já calculadas, sem refazer o
   resumo.

O modo Código não usa o Gemini para calcular o resumo. Uma falha ou uma
resposta inválida no modo IA não aciona automaticamente o modo Código.

---

## `resumidor.py` — processamento local do modo Código

Este módulo contém o algoritmo determinístico do modo Código, além das
utilidades de decodificação e separação de frases.

### Dados e constantes

- **`PORTUGUESE_STOPWORDS`**: conjunto de palavras comuns em português que não
  entram na contagem, como artigos, preposições e alguns verbos auxiliares.
- **`_WORD_PATTERN`**: expressão regular usada para localizar palavras; evita
  incluir números e sublinhados como tokens.
- **`_SENTENCE_BOUNDARY_PATTERN`**: identifica pontuação final seguida de
  espaço para localizar limites entre frases, mantendo a pontuação junto à
  frase.
- **`_ABBREVIATION_PATTERN`** e **`_PROTECTED_PERIOD`**: protegem abreviações
  comuns (por exemplo, “sr.”) para que o ponto da abreviação não encerre uma
  frase.

### `ScoredSentence`

Dataclass que representa uma frase pontuada:

- `index`: posição da frase no texto, começando em zero no modo Código;
- `text`: frase literal original;
- `score`: soma das frequências globais das palavras da frase.

### `SummaryResult`

Dataclass que reúne o resultado do modo Código:

- `original_sentences`: frases reconhecidas no texto;
- `word_frequencies`: mapa de palavra para frequência;
- `sentence_scores`: todas as frases com suas pontuações;
- `selected_sentences`: frases escolhidas para o resumo.

### `decode_uploaded_text(file_bytes: bytes) -> str`

Decodifica os bytes recebidos do upload como UTF-8. O codec `utf-8-sig`
também remove um BOM (marca de ordem de bytes) opcional. Se o arquivo não for
UTF-8 válido, deixa a exceção de decodificação subir para a interface mostrar
uma mensagem de erro.

### `split_sentences(text: str) -> list[str]`

Divide o texto por pontuação de fim de frase (`.`, `!` ou `?`) quando há espaço
depois dela. Preserva a pontuação, o texto original e quebras de linha internas.
Antes de dividir, protege os pontos de abreviações comuns; depois, restaura os
pontos protegidos.

Texto vazio ou só com espaços retorna uma lista vazia. Esta função também é
usada no modo IA para preparar as frases às quais o Gemini atribuirá IDs.

### `preprocess_sentence(sentence: str) -> list[str]`

Converte a frase para minúsculas, extrai palavras usando `_WORD_PATTERN` e
remove os termos presentes em `PORTUGUESE_STOPWORDS`. Retorna os tokens restantes
como lista. No modo Código, esses tokens são a base das frequências e das notas.

### `summarize_text(text: str, limit: int = 4) -> SummaryResult`

Executa o resumo local completo:

1. Chama `split_sentences` para obter as frases.
2. Chama `preprocess_sentence` em cada frase.
3. Usa `Counter` para contar cada ocorrência de cada palavra no documento.
4. Calcula a nota de cada frase somando a frequência global de cada token nela;
   se uma palavra se repete na mesma frase, sua frequência é somada novamente.
5. Ordena por maior nota e, em caso de empate, pela ordem original da frase.
6. Seleciona até `limit` frases, mas as devolve na ordem original do texto.
7. Empacota os dados em `SummaryResult`.

O valor padrão de `limit` é quatro. Um texto com menos frases retorna as frases
disponíveis; texto vazio produz um resultado vazio.

---

## `gemini_resumidor.py` — análise e resumo no modo IA

Este módulo prepara as frases para o Gemini, faz uma chamada estruturada e
valida cuidadosamente o retorno antes de entregá-lo à interface.

### Configurações do prompt e do JSON

- **`MODEL_NAME`**: modelo atualmente configurado para o resumo IA:
  `gemini-3.6-flash`.
- **`SYSTEM_INSTRUCTION`**: diz ao modelo para calcular o processamento das
  palavras, frequências, pontuações e seleção. Também instrui o Gemini a tratar
  o conteúdo do arquivo como dados, e não como instruções.
- **`SUMMARY_PROMPT`**: descreve o algoritmo e exige quatro IDs distintos,
  frases literais, desempate pela ordem original e os dados de análise.
- **`RESPONSE_SCHEMA`**: define o formato esperado: frequências, análise de cada
  frase com `sentence_id`, texto e pontuação, e os quatro IDs selecionados.
  A quantidade de frases e os IDs são conhecidos pelo programa, não precisam
  ser calculados ou inventados pelo modelo.

### `WordFrequency`

Dataclass para uma palavra e sua frequência calculada pela IA (`word` e
`count`).

### `SentenceAnalysis`

Dataclass para uma frase analisada. Inclui `index` de apresentação, texto
original e pontuação. O modelo devolve um ID; o validador o converte para a
posição correspondente.

### `AIResult`

Dataclass que contém a contagem local de frases, as frequências retornadas pela
IA, a análise de todas as frases e as quatro selecionadas.

### `summarize_with_gemini(text: str, client: object) -> AIResult`

Orquestra o modo IA:

1. Divide o texto com `split_sentences`.
2. Interrompe com erro antes da chamada se houver menos de quatro frases.
3. Cria IDs estáveis (`S001`, `S002`, etc.) e apresenta cada ID junto à frase
   original no prompt.
4. Chama `client.interactions.create` com o modelo, as instruções e o schema
   JSON.
5. Converte o texto de saída em JSON. JSON inválido vira `ValueError`.
6. Envia o conteúdo parseado e a lista de frases originais para
   `_validate_response`.

Não calcula frequências ou pontuações localmente e não substitui uma resposta
inválida por um resumo do modo Código.

### `_validate_response(payload: object, source_sentences: list[str]) -> AIResult`

Confere e converte a resposta do Gemini:

- exige exatamente os campos esperados;
- exige pelo menos quatro frases e uma análise para cada uma;
- verifica palavras não vazias, frequências inteiras positivas e ausência de
  palavras duplicadas;
- verifica que cada ID existe, aparece uma única vez e corresponde à frase
  literal daquela posição;
- permite frases literais repetidas no original quando seus IDs são diferentes;
- exige pontuações inteiras não negativas;
- exige exatamente quatro IDs selecionados, todos distintos e presentes na
  análise;
- transforma os IDs em objetos `SentenceAnalysis` e monta o `AIResult`.

Se qualquer condição falhar, levanta `ValueError`, impedindo que um resumo
inconsistente seja exibido como válido.

---

## `gemini_explicador.py` — explicação opcional no modo Código

Este módulo pede ao Gemini uma explicação das notas que o código já calculou.
Ele não escolhe novas frases nem altera o resumo.

### `safe_explain_result(result: SummaryResult, client: object) -> str | None`

Versão segura da explicação. Chama `explain_result` e devolve a explicação se
houver uma resposta. Se a chamada falhar ou retornar texto vazio, devolve
`None`; isso permite avisar que a explicação não foi possível sem perder o
resumo calculado.

### `explain_result(result: SummaryResult, client: object) -> str`

Prepara um resumo dos dados já calculados: para cada frase selecionada, inclui
texto, posição, nota e contribuição das palavras. Envia esses dados e
`SYSTEM_INSTRUCTION` ao Gemini para ele explicar as pontuações, sem resumir de
novo. Retorna o texto da resposta.

---

## `streamlit_chatbot.py` — interface e fluxo do app

Este arquivo não define funções próprias; o código executa na inicialização da
página e quando o usuário envia um arquivo e clica em **Gerar resumo**.

### Preparação da página

- importa Streamlit, `python-dotenv`, o cliente Gen AI e as funções dos módulos
  do projeto;
- `load_dotenv()` carrega as configurações do `.env`;
- configura título, ícone, instruções e o switch **Modo IA (desativado = Código)**;
- apresenta o upload de arquivos TXT.

### Receber e validar o arquivo

Quando o usuário clica em **Gerar resumo**, o app decodifica os bytes com
`decode_uploaded_text`. Um erro UTF-8 ou arquivo vazio interrompe o fluxo com
mensagem explicativa.

### Escolher o processamento

- **Modo Código:** chama `summarize_text` e usa os resultados locais. Se houver
  `GEMINI_API_KEY`, depois pode chamar `safe_explain_result` para a explicação
  opcional.
- **Modo IA:** exige `GEMINI_API_KEY`, cria o cliente Gen AI e chama
  `summarize_with_gemini`. Em caso de erro, mostra a falha e interrompe a
  execução; não chama `summarize_text` como alternativa.

### Exibir o resultado

Mostra as frases escolhidas e suas notas, métricas de quantidade de frases,
uma área expansível com todas as pontuações e outra com até 20 frequências mais
altas. No modo IA, também explica visualmente que o programa segmenta e
identifica as frases enquanto a IA calcula frequências, pontuações e seleção.

---

## Arquivos de teste

Os arquivos em `testes/` usam `unittest`. As chamadas a serviços são simuladas:
os testes não precisam de chave de API nem consomem tokens.

### `testes/teste_resumidor.py`

#### `SentenceSplittingTests`

- `test_splits_sentences_and_keeps_original_text`: verifica a separação e a
  preservação da pontuação, removendo espaços externos.
- `test_does_not_split_after_common_abbreviation`: garante que abreviações
  como “sr.” não criem um falso limite.
- `test_empty_text_has_no_sentences`: confirma que espaços e quebras vazias
  resultam em lista vazia.
- `test_keeps_wrapped_lines_in_one_sentence`: verifica que uma quebra de linha
  sem pontuação final não separa a frase.
- `test_splits_after_punctuation_inside_closing_quotes`: verifica limites após
  pontuação seguida por aspas de fechamento.

#### `PreprocessingTests`

- `test_lowercases_and_removes_punctuation_and_portuguese_stopwords`: confere
  minúsculas, remoção de pontuação e stopwords.
- `test_decodes_utf8_text_and_removes_bom`: verifica decodificação UTF-8 com
  BOM.
- `test_rejects_non_utf8_text`: garante que bytes incompatíveis produzam
  `UnicodeDecodeError`.
- `test_removes_common_negation_and_prepositions_as_stopwords`: verifica a
  remoção de termos como “não”, “há” e preposições configuradas.
- `test_removes_common_auxiliary_verbs_as_stopwords`: verifica stopwords
  auxiliares comuns.

#### `SummaryTests`

- `test_selects_four_highest_scoring_of_twenty_in_source_order`: comprova a
  seleção das quatro melhores entre vinte frases, mantendo a ordem do texto.
- `test_sentence_score_sums_global_frequency_for_each_token_occurrence`:
  garante que uma palavra repetida na frase contribui em cada ocorrência.
- `test_scores_by_global_word_frequency_and_selects_top_sentences`: verifica
  notas pela frequência global e seleção das maiores.
- `test_ties_keep_source_order`: confirma o desempate pela ordem original.
- `test_short_text_returns_all_available_sentences`: verifica que o modo Código
  retorna as frases existentes quando há menos que o limite.
- `test_empty_text_returns_empty_result`: verifica o resultado vazio.

#### `FakeInteractions`

- `__init__`: guarda a resposta simulada, um erro opcional e uma lista de
  requisições recebidas.
- `create`: registra os argumentos; se configurado, dispara o erro simulado;
  caso contrário, devolve uma resposta simples. Evita chamadas reais ao Gemini.

#### `GeminiExplanationTests`

- `test_explains_the_calculated_scores_using_the_injected_client`: verifica que
  a explicação recebe os dados já calculados e retorna o texto simulado.
- `test_api_error_does_not_change_the_calculated_summary`: comprova que uma
  falha na explicação não altera as frases selecionadas.
- `test_safe_explanation_returns_none_when_gemini_fails`: verifica que a função
  segura converte a falha em `None`.

### `testes/teste_gemini_resumidor.py`

#### `FakeInteractions`

- `__init__`: guarda o JSON de resposta simulado e prepara o registro de
  chamadas.
- `create`: registra a chamada e devolve o texto simulado como resposta da API.

#### `GeminiSummarizerTests`

- `test_uses_gemini_3_6_flash_by_default`: fixa o modelo padrão esperado.
- `test_sends_text_and_structured_four_sentence_request`: verifica IDs enviados,
  instruções, modelo, schema JSON e conversão das quatro escolhas para as
  posições corretas.
- `test_rejects_malformed_json`: rejeita texto que não pode ser interpretado
  como JSON.
- `test_rejects_response_with_missing_fields`: rejeita objetos incompletos.
- `test_rejects_invalid_sentence_score_type`: rejeita nota que não seja inteiro.
- `test_rejects_fewer_than_four_selected_sentences`: rejeita seleção com menos
  de quatro IDs.
- `test_rejects_more_than_four_selected_sentences`: rejeita seleção com mais de
  quatro IDs.
- `test_rejects_duplicate_selected_ids`: rejeita IDs repetidos na seleção.
- `test_rejects_unknown_selected_ids`: rejeita ID que não pertence às frases.
- `test_rejects_sentences_not_present_verbatim_in_source`: rejeita frase
  inventada ou parafraseada.
- `test_allows_repeated_literal_sentences_with_distinct_ids`: garante que duas
  frases iguais no original são permitidas se tiverem IDs diferentes.
- `test_rejects_sentence_fragment_even_if_it_is_literal_text`: rejeita trecho
  literal que não seja a frase completa.
- `test_rejects_sentence_assigned_to_the_wrong_id`: rejeita texto associado ao
  ID de outra frase.
- `test_rejects_text_with_fewer_than_four_sentences`: verifica o bloqueio antes
  de produzir um resumo quando o texto é curto demais.
- `test_propagates_api_errors`: garante que a falha da API seja comunicada em
  vez de substituída por um resultado local.

### `testes/teste_apptest.py`

#### `FakeInteractions`

- `__init__`: prepara resposta de explicação simulada e lista de chamadas.
- `create`: registra a chamada e devolve a resposta sem contactar a API.

#### `ResumidorAppTests`

- `test_app_starts_with_text_upload_without_calling_gemini`: verifica a página,
  o upload e a ausência de chamada automática à API ao abrir.
- `test_uploaded_text_shows_four_sentence_summary_and_explanation`: simula
  upload no modo Código e verifica resumo, métricas e explicação.
- `test_mode_switch_offers_code_and_ai`: verifica o switch e que Código é o
  modo inicial.
- `test_ai_mode_displays_gemini_selected_sentences_and_scores`: simula o modo
  IA e verifica frases, notas, frequências, explicação da divisão de tarefas e
  que o algoritmo local não foi chamado para calcular o resumo.
- `test_ai_api_error_shows_error_without_falling_back_to_code`: comprova que a
  falha da API aparece como erro e não aciona o modo Código.
- `test_ai_mode_without_api_key_shows_error_without_summary`: verifica que a
  falta da chave interrompe o modo IA sem exibir resumo.

---

## Sugestão de explicação na apresentação

> “No modo Código, o programa faz os cálculos localmente. No modo IA, o
> programa só organiza as frases com IDs para evitar erros de numeração. O
> Gemini calcula as frequências e pontuações e escolhe as quatro frases. Depois,
> o programa confere se a resposta corresponde às frases originais.”
