# Resumidor Automático de Textos

Aplicação web em Streamlit que recebe um arquivo TXT com um artigo ou notícia e gera um **resumo extrativo**: seleciona frases do próprio texto usando a frequência das palavras. O programa calcula a pontuação e escolhe as frases; o Gemini é opcional e serve somente para explicar esse cálculo — não cria nem altera o resumo.

## Como funciona

1. Envie um arquivo `.txt` e pressione **Gerar resumo**. O arquivo deve estar codificado em UTF-8.
2. O app separa o conteúdo em frases, preservando o texto original para exibição. Quebras de linha usadas apenas para formatar o texto são mantidas dentro da frase.
3. Para o cálculo, converte as palavras para minúsculas, remove pontuação e stopwords em português.
4. Conta quantas vezes cada palavra restante aparece no texto inteiro.
5. Calcula a pontuação de cada frase somando a frequência global de cada palavra que ocorre nela. Se uma palavra aparecer mais de uma vez na frase, sua frequência contribui a cada ocorrência.
6. Seleciona as quatro frases com maiores pontuações. Empates são resolvidos pela ordem de origem; as frases selecionadas também são exibidas na ordem original do artigo.
7. Mostra a quantidade de frases no texto original e no resumo — por exemplo, **20 frases → 4 frases**. Também permite consultar a pontuação de todas as frases e as 20 palavras mais frequentes.
8. Se `GEMINI_API_KEY` estiver configurada, o Gemini recebe as frases selecionadas e os dados de frequência/pontuação para gerar uma explicação em português. Ele não escolhe, reescreve nem substitui as frases.

Textos com menos de quatro frases usam todas as frases disponíveis. Arquivos vazios, sem frases identificáveis ou que não possam ser decodificados como UTF-8 são informados ao usuário. Se a chave não estiver configurada ou a API falhar, o resumo calculado continua visível; apenas a explicação do Gemini fica indisponível.

## Tecnologias

- Python 3.10+
- Streamlit, para interface e upload do arquivo
- Google Gen AI Python SDK (`google-genai`), para a explicação complementar
- `python-dotenv`, para carregar a chave opcional de `.env`

O pré-processamento, a contagem, a pontuação e a seleção são executados localmente com a biblioteca padrão do Python e não dependem da API.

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

### 2. Configurar o Gemini (opcional)

O resumo funciona sem chave. Para habilitar somente a explicação do Gemini, crie `.env` a partir do exemplo e adicione sua chave:

```powershell
Copy-Item .env.example .env
```

Conteúdo de `.env`:

```text
GEMINI_API_KEY="sua_chave_aqui"
```

A chave pode ser obtida no [Google AI Studio](https://aistudio.google.com/apikey). A aplicação usa o modelo `gemini-3.8-flash` para explicar os cálculos, não para gerar ou selecionar as frases do resumo.

### 3. Iniciar o app

```powershell
make run
```

Ou, manualmente:

```powershell
.venv\Scripts\streamlit.exe run streamlit_chatbot.py
```

Na página, envie um arquivo TXT e pressione **Gerar resumo**. O app apresenta as quatro frases escolhidas, suas pontuações, a contagem de frases original e resumida e, quando disponível, a explicação do Gemini.

## Testes

Os testes do algoritmo, da leitura UTF-8, da integração com o Gemini e do fluxo de upload usam um cliente falso; **não fazem chamadas reais à API**:

```powershell
.venv\Scripts\python.exe -m unittest discover -s testes -v
```

## Arquivos principais

```text
.
├── streamlit_chatbot.py          # interface Streamlit e fluxo de upload
├── resumidor.py                  # leitura, pré-processamento, frequência e seleção
├── gemini_explicador.py          # explicação complementar via Gemini
├── testes/
│   ├── teste_resumidor.py        # algoritmo e integração simulada
│   └── teste_apptest.py          # interface e upload com Streamlit AppTest
├── docs/
│   └── Instrucoes.md             # requisitos da atividade
├── requirements.txt
├── Makefile
└── .env.example
```

