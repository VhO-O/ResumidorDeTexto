# Resumidor Automático de Textos

Aplicação web em Streamlit que recebe um arquivo TXT com um artigo ou notícia e gera um **resumo extrativo** com quatro frases do próprio texto. O usuário escolhe entre dois modos: **Código**, que calcula frequências e seleciona as frases localmente, e **IA**, em que o Gemini analisa as frases e retorna o resultado em JSON validado.

## Como funciona

1. Envie um arquivo `.txt` e pressione **Gerar resumo**. O arquivo deve estar codificado em UTF-8.
   - Há um exemplo pronto em `txt/exemplo.txt`, que pode ser enviado para testar o app.
2. Escolha o modo no switch **Modo IA**:
   - **Desativado — Código:** o app separa as frases, converte palavras para minúsculas, remove pontuação e stopwords, conta frequências e pontua as frases somando a frequência global de cada palavra. Palavras repetidas na frase contribuem a cada ocorrência. Seleciona as quatro maiores pontuações; empates mantêm a ordem original. Com uma chave configurada, o Gemini também pode explicar as pontuações já calculadas.
   - **IA:** o programa separa e identifica as frases com IDs estáveis. O Gemini recebe essas frases e faz o pré-processamento das palavras, conta frequências, calcula as pontuações e escolhe quatro IDs. Um prompt fixo em português orienta o modelo a não parafrasear nem inventar frases. A resposta deve seguir um schema JSON com frequências, pontuações e seleção.
3. O app valida a estrutura da resposta da IA, a quantidade de quatro frases distintas, os IDs e se cada frase corresponde literalmente ao texto original. Os IDs são convertidos para as posições locais e a exibição usa o texto do arquivo.
4. Nos dois modos, o app compara a contagem de frases do original com as quatro do resumo — por exemplo, **20 frases → 4 frases** — e permite consultar as pontuações de todas as frases e as 20 palavras mais frequentes.

O modo Código funciona sem chave de API. O modo IA exige `GEMINI_API_KEY`; se ela estiver ausente, a chamada falhar ou a resposta for inválida, o app mostra um erro e não gera resumo nesse modo (sem fallback automático para Código). A validação verifica formato, IDs e correspondência literal, mas não consegue garantir que o modelo calculou semanticamente as frequências e pontuações corretamente.

Arquivos vazios ou que não possam ser decodificados como UTF-8 são informados ao usuário. O modo IA exige ao menos quatro frases para gerar o resumo solicitado.

## Tecnologias

- Python 3.10+
- Streamlit, para interface e upload do arquivo
- Google Gen AI Python SDK (`google-genai`), para o resumo no modo IA e a explicação opcional no modo Código
- `python-dotenv`, para carregar a chave opcional de `.env`

No modo Código, o pré-processamento, a contagem, a pontuação e a seleção são executados localmente com a biblioteca padrão do Python. No modo IA, o programa apenas separa e identifica as frases; o Gemini faz o pré-processamento das palavras, a contagem, a pontuação e a seleção.

## Instalação e execução

### 1. Criar o ambiente e instalar dependências

Na raiz do projeto:

```powershell
make setup
```

Ou, manualmente no Windows:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Configurar o Gemini (necessário para o modo IA)

O modo Código funciona sem chave. Para habilitar o modo IA, crie `.env` a partir do exemplo e adicione sua chave:

```powershell
Copy-Item .env.example .env
```

Conteúdo de `.env`:

```text
GEMINI_API_KEY="sua_chave_aqui"
```

A chave pode ser obtida no [Google AI Studio](https://aistudio.google.com/apikey). O modo IA usa o modelo `gemini-3.6-flash`, configurado em `gemini_resumidor.py`, para analisar as palavras e selecionar as frases.

### 3. Iniciar o app

```powershell
make run
```

Ou, manualmente:

```powershell
.venv\Scripts\streamlit.exe run streamlit_chatbot.py
```

Na página, deixe o switch **Modo IA** desligado para usar Código ou ligue-o para usar IA. Envie um arquivo TXT — por exemplo, `txt/exemplo.txt` — e pressione **Gerar resumo**. O app apresenta as frases escolhidas, as pontuações, frequências e a comparação entre as contagens.

## Testes

Os testes do algoritmo, da leitura UTF-8, da resposta JSON do Gemini e da interface usam clientes falsos; **não fazem chamadas reais à API**:

```powershell
.venv\Scripts\python.exe -m unittest discover -s testes -v
```

## Arquivos principais

```text
.
├── streamlit_chatbot.py          # interface Streamlit e fluxo de upload
├── resumidor.py                  # leitura, pré-processamento, frequência e seleção
├── gemini_explicador.py          # explicação complementar via Gemini
├── gemini_resumidor.py           # análise e seleção estruturadas pelo Gemini
├── txt/
│   └── exemplo.txt               # texto de exemplo para testar o resumo
├── testes/
│   ├── teste_resumidor.py        # algoritmo local e explicação simulada
│   ├── teste_gemini_resumidor.py # schema e validação da resposta de IA
│   └── teste_apptest.py          # modos, upload e erros com Streamlit AppTest
├── docs/
│   └── Instrucoes.md             # requisitos da atividade
├── requirements.txt
├── Makefile
└── .env.example
```
