# Observatório Enamed

Painel que ajuda coordenadores de cursos de medicina a entender o resultado no Enamed, com os dados públicos do Inep. Mostra também, na residência médica dos hospitais do Enare, a nota de corte e a nota do último convocado da lista de espera, e o que as sociedades médicas publicam sobre os serviços de formação.
Projeto independente, sem vínculo com o Inep, a Ebserh ou a FGV.

**Telas:** visão nacional, página do curso, diagnóstico por área, hospitais do Enare, notas da residência, sociedades médicas, perguntas e método.

**Ferramentas:** Python, SQL (DuckDB), Streamlit, Altair, Power BI (Power Query e DAX) e API da Claude.

## Telas
**Brasil:** quantos cursos há em cada conceito e como os tipos de instituição se comparam.

![Tela Brasil: 73,4% de proficientes em 2026, número de cursos por conceito e distribuição por tipo de instituição](docs/imagens/brasil.png)

**Meu curso:** o resultado oficial com a faixa provável, comparado com o Brasil.

![Tela Meu curso: UFAM de Manaus, conceito 3, 67 de 99 concluintes proficientes e faixa provável de 58,0% a 76,1%](docs/imagens/curso.png)

**Áreas:** estimativa de acertos por área da medicina, para saber o que olhar primeiro.

![Tela Áreas: estimativa de acertos da UFAM em sete áreas, com faixa provável e média de comparação](docs/imagens/areas.png)

## O problema de dados que este projeto trata
O arquivo de notas de 2026 mistura concluintes e alunos do 4º ano sem avisar quem é quem. Usado direto, ele indica
47,9% de proficientes; o número oficial é 73,4%. O projeto separa os grupos pela data prevista de formatura, compara
cada curso com os totais oficiais e esconde o diagnóstico por área quando a conta não fecha.

## Como rodar
Requer [uv](https://docs.astral.sh/uv/). Baixe o repositório e, na raiz do projeto:

```
uv run --no-project --python 3.11 --with-requirements painel/requirements.txt streamlit run painel/app.py
```

O repositório traz só os totais por curso do Enamed. As telas de residência aparecem depois que você gerar os dados do Enare (veja abaixo).

Para recriar os dados, coloque os arquivos do Inep em `dados/brutos/` (`2025/extraido`, `2026/extraido`, `conceito`):

```
uv run --no-project --python 3.11 --with duckdb==2.0.1 --with openpyxl python scripts/carga.py . dados/observatorio.duckdb
uv run --no-project --python 3.11 --with duckdb==2.0.1 --with pandas --with pyarrow python scripts/exportar.py dados/observatorio.duckdb painel/dados
uv run --no-project --python 3.11 --with-requirements painel/requirements.txt python scripts/testar_painel.py
```

Para o Power BI, copie as duas planilhas de `dados/brutos/conceito` para `powerbi/dados`, ponha os arquivos do IBGE em `dados/brutos/ibge` e o do Ministério da Saúde em `dados/brutos/residencia`, e rode:

```
uv run --no-project --python 3.11 --with pandas --with pyarrow python scripts/exportar_powerbi.py
uv run --no-project --python 3.11 --with duckdb==2.0.1 python scripts/coordenadas.py
uv run --no-project --python 3.11 python scripts/residencias.py
bash scripts/aplicar_powerbi.sh
```

Para o Enare, ponha as duas tabelas de vagas de 2025/2026 e o mapa de vagas de 2026/2027 em `dados/brutos/residencia` (nomes e endereços em `docs/pesquisa/dados.md`) e rode, nesta ordem, antes do `aplicar_powerbi.sh`. Os dois primeiros scripts baixam a lista oficial, que traz nomes de pessoas, para uma pasta temporária, guardam só o resultado por programa e apagam a lista. O segundo também lê as convocações no site do Enare. Se você indicar uma pasta sua, apague a lista depois:

```bash
uv run --no-project --python 3.11 --with pymupdf --with pandas --with pyarrow --with openpyxl python scripts/notas_residencia.py
uv run --no-project --python 3.11 --with pymupdf --with pandas --with pyarrow --with openpyxl python scripts/convocados_reserva.py
uv run --no-project --python 3.11 --with pymupdf --with pandas --with pyarrow --with openpyxl python scripts/ultimo_convocado.py
uv run --no-project --python 3.11 --with pymupdf --with pandas --with pyarrow python scripts/vagas_enare.py
uv run --no-project --python 3.11 --with pandas --with pyarrow python scripts/sociedades.py
```

O último script precisa das listas das sociedades em `dados/brutos/sociedades`, copiadas à mão de cada site. Os endereços estão no próprio script. Ele também usa duas listas escritas à mão, que ficam fora do repositório.

## Assistente de perguntas
A página **Perguntas** usa a Claude (modelo `claude-opus-5-6`). A IA não vê o banco nem faz contas: escolhe uma de sete consultas prontas e explica o resultado. Um número que não aparece nas consultas é barrado, mesmo que esteja na pergunta. A trava não confere a quem o número pertence; por isso a tela mostra sempre o trecho "Dos dados", escrito sem IA. Sem chave, a página funciona com as mesmas consultas, sem IA.

Para ligar, defina `ANTHROPIC_API_KEY` no computador ou nos segredos do Streamlit. O uso é pago: defina um limite de gasto no Console da Anthropic, porque o limite de 10 perguntas da página zera quando ela é recarregada. O modelo exige retenção de dados por 30 dias na Anthropic.

```
uv run --no-project --python 3.11 --with-requirements painel/requirements.txt python scripts/testar_assistente.py
```

Esse teste não tem custo: confere as consultas com valores tirados das planilhas brutas e usa uma IA simulada. Com `--api`, faz 18 perguntas à IA de verdade e mede os acertos (pago). **Essa medição ainda não foi feita.**

`powerbi/dados`, os três arquivos do Enare em `painel/dados` (`notas_residencia`, `vagas_enare_2026` e `hospitais_enare`), os dois das sociedades (`classificacao_sociedades` e `sociedades`) e os dois arquivos de convocados em `docs/pesquisa` ficam fora do repositório até as licenças serem confirmadas.

## Como funciona
`TXT e XLSX do Inep → DuckDB (bruto, tratado, análise) → 27 testes → Parquet agregado → Streamlit`

- `sql/esquema.sql`: tabelas, visões e testes
- `scripts/`: carga, exportação e validação
- `painel/`: aplicativo e dados agregados por curso
- `docs/pesquisa/`: decisões, fontes e limites

## Limites
- O diagnóstico por área é estimativa. Fica oculto em 39 dos 352 cursos.
- 2025 vem da planilha oficial atualizada em 07/07/2026. Três cursos não têm resultado publicado, dois deles por decisão judicial; o projeto não calcula valor no lugar. Os demais somam 67,6%, contra 66,9% divulgados. A causa da diferença é desconhecida.
- Os painéis trazem os 352 cursos com concluintes em 2026. Ficam fora 36 cursos só com 4º ano e 11 que só aparecem em 2025.
- Notas da residência: só do Enare 2025/2026 (1.952 programas); USP, SUS-SP e outras seleções próprias não entram. É a menor nota de quem ocupou vaga da ampla após a 3ª oportunidade.
- Bônus de 10%: vai para quem concluiu residência em Medicina de Família e Comunidade ou participou do Provab. A lista oficial não diz qual dos dois, e parte vem de decisão judicial provisória. O asterisco (*) marca a nota que já inclui o bônus.
- Sociedades médicas: achamos nota ou nível em só 4 (CBR, SBA, SBCT e ABORL-CCF, esta de 2023). As escalas não se comparam. Dos 1.952 programas do Enare, 85 têm nota ou nível e 2 aparecem como "não elegível em 2025" (ainda sem um ciclo completo), ligados à mão; ficar sem não é nota ruim.
- A nota da residência não mede a qualidade do hospital. Com um só aprovado, a nota de corte é a dele.
- Nota do último convocado: em 1.062 programas, só da ampla concorrência e de chamadas até 31/03/2026. Convocado não é matriculado, e a nota não prevê a próxima edição. As 55 linhas da Lista de Espera Nacional e um programa sem vaga na tabela oficial ficam só na planilha de `docs/pesquisa`.
- Hospitais do Enare: a edição 2026/2027 tem só as vagas, porque a seleção não terminou. O nome do hospital pode mudar de uma edição para outra: a lista tem 394 pares de nome e cidade, e 256 aparecem nas duas.
- Não há ranking: em 329 de 342 cursos a faixa de incerteza alcança mais de um conceito.
- Fonte dos dados do Enamed: [Inep](https://www.gov.br/inep/), microdados e planilhas de conceito de 2025 e 2026. O repositório traz só totais e estimativas por curso, não os arquivos originais. A licença de reuso ainda não foi confirmada com o Inep: consulte o instituto antes de um uso comercial.

## Versão em Power BI
Tratamento em Power Query, modelo estrela, 62 medidas em DAX e nove páginas (Brasil, Faculdades, Mapa, Meu curso, Áreas, Hospitais Enare, Notas residência, Sociedades e Residências). Siga [powerbi/ROTEIRO.md](powerbi/ROTEIRO.md).
Conferência das contas: `uv run --no-project --python 3.11 --with pandas --with pyarrow --with openpyxl python scripts/testar_powerbi.py`
