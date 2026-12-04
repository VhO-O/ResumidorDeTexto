## 5. Resumidor Automático de Textos

Produzir automaticamente um resumo utilizando as frases mais importantes de um texto.

### Requisitos mínimos

**Entrada:** Arquivo TXT contendo um artigo ou notícia.

### Processamento

**Etapa 1: Pré-processamento**
* Converter para minúsculas.
* Remover pontuações.
* Remover stopwords.

**Etapa 2: Cálculo de relevância**
* Calcular frequência das palavras.
* Atribuir pontuação para cada frase.
* Somar a frequência das palavras presentes em cada frase.

**Etapa 3: Seleção**
* Selecionar as frases com maior pontuação.

### Saídas
* Comparar tamanho original e resumido.
  * Texto original: 20 frases
  * Resumo: 4 frases mais relevantes