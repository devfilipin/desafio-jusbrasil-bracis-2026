# Caça-Alucinações · BRACIS 2026 × Jusbrasil

Solução determinística para identificação, resolução e classificação de citações jurídicas nos documentos do desafio.

A solução recebe:

1. um banco SQLite no formato oficial do desafio;
2. uma pasta contendo os arquivos `.txt`;
3. o caminho do arquivo CSV de saída.

Toda a execução ocorre em Docker e sem acesso à internet.

## Execução rápida

### Pré-requisito

- Docker instalado e em execução.

Nenhuma instalação de Python ou biblioteca adicional é necessária na máquina hospedeira.

### Comando

Na raiz do repositório, execute:

```bash
bash run.sh <caminho_db> <pasta_txt> <arquivo_saida.csv>
```

Exemplo:

```bash
bash run.sh \
  ./desafio1_bracis.db \
  ./txt \
  ./submission.csv
```

Ao final, o arquivo informado no terceiro argumento será criado.

Exemplo esperado:

```text
submission.csv
```

## Entradas

### 1. Banco canônico

Primeiro argumento do `run.sh`:

```text
<caminho_db>
```

Deve apontar para um banco SQLite com o mesmo esquema da base oficial fornecida pela organização.

Exemplo:

```text
./desafio1_bracis.db
```

A solução constrói em tempo de execução os índices e estruturas auxiliares necessários. Nenhum dado do banco de desenvolvimento é embutido na solução.

### 2. Pasta de documentos

Segundo argumento:

```text
<pasta_txt>
```

A pasta deve conter os documentos de entrada no formato `.txt`.

Exemplo:

```text
txt/
├── documento_001.txt
├── documento_002.txt
└── documento_003.txt
```

Não há dependência da quantidade nem do nome específico dos documentos. O campo `documento_id` da saída corresponde ao nome do arquivo sem a extensão `.txt`.

## Saída

Terceiro argumento:

```text
<arquivo_saida.csv>
```

A solução gera diretamente o CSV no formato de submissão do desafio:

```text
documento_id,citacoes
```

Cada citação na coluna `citacoes` é serializada como:

```text
inicio,fim,classificacao,id_canonico,confianca
```

Quando houver várias citações no mesmo documento, elas são separadas por `|`.

Exemplo:

```text
1284,1302,real,2106313729,-|3401,3445,incompleta,-,-
```

A solução não utiliza o bônus opcional de confiança; por isso o campo `confianca` é emitido como `-`.

## O que o `run.sh` faz

O script executa automaticamente as etapas abaixo:

1. valida os caminhos recebidos;
2. constrói a imagem Docker da solução;
3. monta o `.db`, a pasta de `.txt` e o diretório de saída no container;
4. executa o container com `--network none`;
5. processa todos os arquivos `.txt`;
6. gera o CSV final no caminho solicitado.

Não há etapas manuais entre a entrada e a geração da saída.

## Abordagem

O pipeline é inteiramente determinístico e baseado na base canônica recebida em tempo de execução.

Ele realiza:

- detecção das citações e respectivos spans no texto original;
- normalização de abreviações, formatação e ruídos de OCR;
- identificação de jurisprudência, súmulas e dispositivos legais;
- reconstrução dos índices de resolução a partir do `.db` recebido;
- resolução das citações contra a cobertura canônica;
- classificação em `real`, `inventada` ou `incompleta`;
- geração direta do CSV final.

O `goldenset` não é utilizado durante a execução da solução.

## Reprodutibilidade

A solução:

- não utiliza APIs externas;
- não acessa a internet durante a execução;
- não utiliza modelos pagos ou fechados;
- não utiliza modelos generativos;
- não depende de GPU;
- não possui caminhos absolutos;
- não depende de arquivos existentes apenas na máquina de desenvolvimento;
- não utiliza amostragem ou componentes aleatórios;
- produz saída determinística para a mesma entrada.

## Ambiente

O container utiliza:

```text
Python 3.12
```

A implementação usa apenas a biblioteca padrão do Python. Não existem pesos de modelos ou artefatos externos adicionais.

## Estrutura do repositório

```text
.
├── Dockerfile
├── README.md
├── run.sh
├── main.py
├── extractor.py
└── resolver.py
```

### Arquivos principais

- `run.sh` — ponto de entrada único da solução;
- `main.py` — coordena leitura dos documentos e geração do CSV;
- `extractor.py` — identifica e normaliza as citações;
- `resolver.py` — constrói os índices da base canônica e resolve/classifica as citações;
- `Dockerfile` — define o ambiente reproduzível de execução.

## Exemplo completo

Considerando a seguinte estrutura externa:

```text
avaliacao/
├── base.db
└── txt/
    ├── doc_a.txt
    └── doc_b.txt
```

A partir da raiz deste repositório:

```bash
bash run.sh \
  /caminho/avaliacao/base.db \
  /caminho/avaliacao/txt \
  /caminho/avaliacao/submission.csv
```

Resultado:

```text
/caminho/avaliacao/submission.csv
```

## Mensagens de erro

O `run.sh` encerra com erro explícito caso:

- o banco informado não exista;
- a pasta de `.txt` não exista;
- o Docker não consiga construir ou executar a imagem.

O programa também encerra caso não encontre nenhum arquivo `.txt` na pasta de entrada.
