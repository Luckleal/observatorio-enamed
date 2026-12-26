# Banco de dados do Observatório Enamed

Situação em 24/12/2026. O esquema está em [`sql/esquema.sql`](../../sql/esquema.sql).

## Decisões em resumo

1. **Agora: DuckDB 2.0**, um arquivo local, sem servidor, conta ou custo.
2. **O painel público lê arquivos Parquet pequenos**, gerados pelo banco. As duas visões principais somam cerca de 160 KB.
3. **Evolução:** DuckDB, depois dbt, depois uma cópia da camada de análise em PostgreSQL. BigQuery só se as vagas pedirem nuvem.
4. **Não existe chave de aluno no modelo.** Arquivos só se encontram agregados por ano e curso.
5. **Cada curso tem dois níveis de confiança:** um para o resultado e outro para as notas por área.

## 1. Qual banco usar

Preços e limites consultados nas páginas oficiais em 24/12/2026. Podem mudar.

| Opção | Custo e limites grátis | Painel público | Peso no currículo (avaliação minha) |
|---|---|---|---|
| **DuckDB** | Gratuito, código aberto, sem cota | Bom com arquivo só de leitura ou Parquet publicado junto do app. Um processo grava por vez, [vários podem ler](https://duckdb.org/docs/2.0/connect/concurrency.html) | Bom: SQL analítico moderno. Menos citado em vagas do que PostgreSQL |
| **SQLite** | Gratuito, sem cota | Funciona, com [um gravador por vez](https://www.sqlite.org/whentouse.html). Tipagem frouxa por padrão e feito para transações, não para análise | Básico |
| **PostgreSQL local** | Gratuito; exige instalar um servidor | Não serve sozinho: o painel na internet não alcança o seu computador | Alto: muito usado em empresas |
| **Supabase** (PostgreSQL) | [500 MB por projeto, 2 projetos ativos, 5 GB de saída](https://supabase.com/pricing). Sem backup automático. [Pausa após 7 dias de pouca atividade](https://supabase.com/docs/guides/platform/free-project-pausing). Pago a partir de US$ 25/mês | Risco de o painel cair por pausa | Alto |
| **Neon** (PostgreSQL) | [1 GB por projeto, 100 horas de computação por projeto ao mês, 5 GB de saída, sem cartão](https://neon.com/pricing). Dorme após 5 minutos e volta na consulta seguinte | A melhor opção PostgreSQL gratuita para este caso | Alto |
| **BigQuery** | Cota grátis: [10 GiB e 1 TiB de consultas por mês](https://cloud.google.com/bigquery/pricing). [Sandbox sem cartão](https://docs.cloud.google.com/bigquery/docs/sandbox): tabelas expiram em 60 dias, sem `INSERT`/`UPDATE`/`DELETE` | Exige credencial no app; fora do sandbox, o excedente é cobrado (US$ 6,25 por TiB) | Alto em vagas de nuvem Google |

### Por que DuckDB

- São cerca de 98 mil provas e 703 combinações de curso e ano. Nenhuma opção paga ou de nuvem se justifica pelo volume.
- Lê os `.txt` do Inep direto e recriou o banco inteiro em cerca de 4 segundos no teste.
- O SQL aprendido aqui (CTE, janelas, chaves) vale também em PostgreSQL e BigQuery, com ajustes de sintaxe.

**Cuidado com versões.** O DuckDB 2.0 grava um formato que versões antigas não abrem. Confirmei: a versão 1.4.4 recusou o arquivo. Se o KNIME ou o Power BI trouxer um DuckDB antigo, entregue Parquet ou CSV, ou grave com `ATTACH 'arquivo.duckdb' (STORAGE_VERSION 'v1.4.0')`. Uma tabela gravada assim abriu na 1.4.4.

### Caminho de evolução

| Etapa | O que muda | Quando fazer |
|---|---|---|
| 1. DuckDB + SQL puro | O que está neste documento | Agora |
| 2. dbt + DuckDB | Transformações viram modelos com testes e documentação | Quando o painel estiver no ar e o SQL estiver confortável |
| 3. PostgreSQL no Neon | Copiar só a camada `analise` | Quando quiser mostrar banco cliente-servidor e controle de acesso |
| 4. BigQuery | Refazer a camada `analise` no sandbox | Só para vagas que peçam Google Cloud |

O painel deve continuar lendo Parquet mesmo na etapa 3. Assim ele não cai quando o serviço gratuito dormir ou mudar de regra.

## 2. Modelo

### Camadas

| Camada | Conteúdo | Regra |
|---|---|---|
| `bruto` | Cópia dos arquivos, tudo em texto. No ARQ3, só as colunas usadas | Nunca corrigir aqui |
| `tratado` | Tipos corretos, chaves, dimensões e fatos | Toda regra de negócio fica visível no SQL |
| `analise` | Visões prontas para o painel | Só agregados por curso |
| `qualidade` | Contagens esperadas e testes | A carga falha se um teste falhar |

### Tabelas e granularidade

| Tabela | Uma linha é | Chave |
|---|---|---|
| `dim_edicao` | um ano do exame | `nu_ano` |
| `dim_curso` | um curso | `co_curso` |
| `dim_curso_edicao` | a foto do curso em um ano | `nu_ano, co_curso` |
| `dim_area_edicao` | uma área em um ano e tipo de aplicação | `nu_ano, in_reaplicacao, nr_area` |
| `dim_categoria`, `dim_organizacao`, `dim_uf` | um código do Inep ou do IBGE | o código |
| `fato_inscricao` | ano, curso e tipo de inscrição (ARQ1) | os três campos |
| `fato_conceito_oficial` | ano e curso (planilha oficial) | os dois campos |
| `corte_concluinte` | a data usada para separar concluintes no curso | `nu_ano, co_curso` |
| `prova_anonima` | uma prova do ARQ3 | **nenhuma, de propósito** |
| `fato_questionario` | contagem de uma resposta em um curso e ano | ano, curso, pergunta, resposta |

```mermaid
erDiagram
    dim_edicao ||--o{ dim_curso_edicao : tem
    dim_curso ||--o{ dim_curso_edicao : "foto anual"
    dim_categoria ||--o{ dim_curso_edicao : classifica
    dim_organizacao ||--o{ dim_curso_edicao : classifica
    dim_uf ||--o{ dim_curso_edicao : localiza
    dim_edicao ||--o{ dim_area_edicao : define
    dim_curso_edicao ||--o{ fato_inscricao : ""
    dim_curso_edicao ||--o| fato_conceito_oficial : ""
    dim_curso_edicao ||--|| corte_concluinte : ""
    dim_curso_edicao ||--o{ prova_anonima : ""
    dim_curso_edicao ||--o{ fato_questionario : ""

    dim_curso_edicao {
        int nu_ano PK
        int co_curso PK
        int co_ies
        varchar no_ies
        int co_categoria FK
        int co_organizacao FK
        int co_uf FK
    }
    fato_conceito_oficial {
        int nu_ano PK
        int co_curso PK
        int qt_participantes
        int qt_proficientes
        int co_conceito "nulo se SC"
    }
    prova_anonima {
        int nu_ano FK
        int co_curso FK
        decimal vl_nota
        varchar tp_grupo "estimado em 2026"
    }
    fato_questionario {
        int nu_ano PK
        int co_curso PK
        varchar co_pergunta PK
        varchar co_resposta PK
        int qt_respostas
    }
```

### Histórico entre edições

A fonte é anual, então `dim_curso_edicao` guarda uma foto por ano. Se um curso mudar de categoria, 2025 continua com a categoria de 2025. É mais simples que o histórico com data de início e fim (SCD tipo 2) e suficiente aqui.

- **342 cursos** aparecem nos dois anos; em 340 deles há concluintes em 2026.
- **Percentual de proficientes:** o dicionário de 2026 diz que a nota foi equalizada com 2025. A régua é comparável, mas o público mudou: 39.794 concluintes inscritos em 2025 e 27.440 em 2026. Trate variação como triagem.
- **Fontes diferentes:** 2025 vem dos microdados e 2026, da planilha. A coluna `tp_fonte` precisa aparecer no painel. Veja a diferença de 2025 em [estatistica.md](estatistica.md).
- **Áreas:** nunca comparar 2025 com 2026. São 5 áreas contra 7 e itens diferentes.

### Itens por área: não use o máximo do dicionário

O dicionário de 2026 junta aplicação e reaplicação, e a soma dá 97 para uma prova de 94 itens. Deduzi os itens pelo maior acerto observado, e a soma fecha com `NU_ITEM`:

| Prova | CM | Ped | Cir | GO | MFC | SC | SM | Total |
|---|---|---|---|---|---|---|---|---|
| 2025 (MFC inclui Saúde Coletiva) | 19 | 18 | 17 | 17 | 19 | – | – | 90 |
| 2026, aplicação | 16 | 15 | 14 | 16 | 13 | 10 | 10 | 94 |
| 2026, reaplicação | 12 | 16 | 14 | 16 | 15 | 10 | 10 | 93 |

O arquivo do público geral foi necessário para fechar a reaplicação.

### Separação dos concluintes de 2026

Reproduzi em SQL o corte por curso descrito em [estatistica.md](estatistica.md). Só o número de concluintes do ARQ1 define o corte; participantes e proficientes ficam para o teste.

| Total igual ao oficial | Corte único em 2027/1 | Corte por curso, no banco |
|---|---|---|
| Inscritos (352 cursos) | 303 | **312** |
| Participantes (342 com resultado) | 299 | **308** |
| Proficientes (342 com resultado) | 307 | **313** |

Total igual não prova que cada prova foi classificada certo: trocas podem se compensar.

### Confiabilidade por curso

`analise.confiabilidade_curso` responde a duas perguntas. Todos os limites são escolhas do projeto, não regras do Inep.

| Indicador | Alta | Média | Abaixo disso |
|---|---|---|---|
| `nivel_resultado`: o percentual é estável? | 50 ou mais participantes e presença de pelo menos 90% | 20 ou mais participantes | baixa, ou "sem resultado" |
| `nivel_area`: as notas por área são dos concluintes? | três totais iguais aos oficiais e 30 ou mais participantes | 20 ou mais participantes e diferença de até 3 pessoas e 3% | oculto: não mostrar as áreas |

| Cursos em 2026 | Alta | Média | Baixa | Sem resultado ou oculto |
|---|---|---|---|---|
| `nivel_resultado` | 234 | 104 | 4 | 10 |
| `nivel_area` | 281 | 32 | – | 39 |

A visão também traz o intervalo de Wilson de 95%. Como todos os concluintes fazem o exame, ele indica quanto o número oscilaria com turmas parecidas, não erro de amostra. Em 2025 não há referência oficial na pasta, então `nivel_area` só mede tamanho.

## 3. Carga e consultas

`esquema.sql` cria a estrutura. A carga abaixo ainda não existe em `scripts/`; salve-a como `scripts/carga.py` para adotá-la. Ela recria tudo do zero e só substitui o banco anterior se os testes passarem.

```bash
uv run --no-project --with duckdb --with openpyxl python scripts/carga.py . observatorio.duckdb
```

```python
# carga.py RAIZ ARQUIVO.duckdb   (recria o banco do zero)
import pathlib, sys, duckdb, openpyxl

raiz, banco = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
provisorio = banco.with_suffix(".provisorio")
provisorio.unlink(missing_ok=True)
con = duckdb.connect(str(provisorio))
con.execute((raiz / "sql/esquema.sql").read_text(encoding="utf-8"))

def ler(ano, n):
    nome = f"microdados_enade_{ano}_arq{n}.txt"
    pasta = raiz / "dados/brutos" / str(ano) / "extraido"
    f = next(p for p in pasta.rglob("*.txt") if p.name.lower() == nome)
    return (f"read_csv('{f.as_posix()}', delim=';', header=true, all_varchar=true, "
            "quote='', escape='', nullstr='')")

for ano in (2025, 2026):
    for n in (1, 3):   # BY NAME preenche com nulo o que não existe na edição
        colunas = [c[0] for c in con.execute(f"DESCRIBE bruto.enade_arq{n}").fetchall()]
        existentes = [c[0] for c in con.execute(f"DESCRIBE SELECT * FROM {ler(ano, n)}").fetchall()]
        lista = ", ".join(c for c in colunas if c in existentes)
        con.execute(f"INSERT INTO bruto.enade_arq{n} BY NAME SELECT {lista} FROM {ler(ano, n)}")

aba = openpyxl.load_workbook(raiz / "dados/brutos/conceito/conceito_enamed_2026.xlsx",
                             read_only=True, data_only=True).worksheets[0]
linhas = [[None if v is None else str(v) for v in l[:20]]
          for l in aba.iter_rows(min_row=2, values_only=True) if l[9] is not None]
con.executemany(f"INSERT INTO bruto.conceito VALUES ({','.join('?' * 20)})", linhas)

con.execute("""
INSERT INTO tratado.dim_curso SELECT DISTINCT CO_CURSO::INTEGER FROM bruto.enade_arq1;

INSERT INTO tratado.dim_curso_edicao
SELECT DISTINCT a.NU_ANO::INTEGER, a.CO_CURSO::INTEGER, a.CO_IES::INTEGER, c.no_ies, c.sg_ies,
       a.CO_CATEGAD::INTEGER, a.CO_ORGACAD::INTEGER, a.CO_UF_CURSO::INTEGER,
       a.CO_MUNIC_CURSO::INTEGER, c.no_municipio
FROM bruto.enade_arq1 a
LEFT JOIN bruto.conceito c ON c.nu_ano = a.NU_ANO AND c.co_curso = a.CO_CURSO;

INSERT INTO tratado.fato_inscricao
SELECT NU_ANO::INTEGER, CO_CURSO::INTEGER, TP_INSCRICAO::INTEGER, count(*)
FROM bruto.enade_arq1 GROUP BY ALL;

INSERT INTO tratado.fato_conceito_oficial
SELECT nu_ano::INTEGER, co_curso::INTEGER, qt_inscritos::INTEGER, qt_participantes::INTEGER,
       qt_proficientes::INTEGER, pc_proficientes::DECIMAL(5,4), nullif(co_conceito, 'SC')::INTEGER
FROM bruto.conceito;

INSERT INTO tratado.corte_concluinte
WITH tipos AS (          -- quantos de cada tipo existem no curso (ARQ1, agregado)
    SELECT nu_ano, co_curso,
           coalesce(sum(qt_inscritos) FILTER (WHERE tp_inscricao = 1), 0) AS n1,
           coalesce(sum(qt_inscritos) FILTER (WHERE tp_inscricao = 3), 0) AS n3
    FROM tratado.fato_inscricao GROUP BY ALL
), datas AS (            -- quantos concluem até cada data (ARQ3, agregado)
    SELECT NU_ANO::INTEGER AS nu_ano, CO_CURSO::INTEGER AS co_curso,
           NU_ANO_CURSO::INTEGER * 10 + IN_SEMESTRE_CURSO::INTEGER AS fim, count(*) AS n
    FROM bruto.enade_arq3 GROUP BY ALL
), acumulado AS (
    SELECT *, sum(n) OVER (PARTITION BY nu_ano, co_curso ORDER BY fim) AS ate FROM datas
), padrao AS (
    SELECT nu_ano, co_curso, coalesce(sum(n) FILTER (WHERE fim <= 20271), 0) AS n_padrao
    FROM datas GROUP BY ALL
), melhor AS (           -- data que chega mais perto do total de concluintes
    SELECT nu_ano, co_curso, arg_min(fim, (abs(ate - n1), fim)) AS fim, min(abs(ate - n1)) AS erro
    FROM acumulado JOIN tipos USING (nu_ano, co_curso) GROUP BY ALL
)
SELECT t.nu_ano, t.co_curso,
       CASE WHEN n1 = 0 OR n3 = 0 THEN NULL
            WHEN n_padrao = n1 OR erro > least(3, 0.03 * n1)
              OR abs(n_padrao - n1) <= erro THEN 20271
            ELSE m.fim END,
       CASE WHEN n1 = 0 OR n3 = 0 THEN 'sem_separacao'
            WHEN n_padrao = n1 THEN 'corte_padrao'
            WHEN erro = 0 THEN 'corte_do_curso'
            WHEN erro <= least(3, 0.03 * n1) AND erro < abs(n_padrao - n1) THEN 'corte_aproximado'
            ELSE 'corte_padrao_sem_ajuste' END
FROM tipos t JOIN padrao p USING (nu_ano, co_curso) JOIN melhor m USING (nu_ano, co_curso);

INSERT INTO tratado.prova_anonima
SELECT a.NU_ANO::INTEGER, a.CO_CURSO::INTEGER, coalesce(IN_REAPLICACAO, '0') = '1', TP_PRES::INTEGER,
       PROFICIENCIA::DECIMAL(6,3), NT_GER::DECIMAL(6,3),
       QT_ACERTO_AREA_1::INTEGER, QT_ACERTO_AREA_2::INTEGER, QT_ACERTO_AREA_3::INTEGER,
       QT_ACERTO_AREA_4::INTEGER, QT_ACERTO_AREA_5::INTEGER, QT_ACERTO_AREA_6::INTEGER,
       QT_ACERTO_AREA_7::INTEGER, NU_ANO_CURSO::INTEGER, IN_SEMESTRE_CURSO::INTEGER,
       CASE WHEN c.nu_corte IS NULL AND i.co_curso IS NOT NULL THEN 'concluinte'
            WHEN c.nu_corte IS NULL THEN 'quartanista'
            WHEN NU_ANO_CURSO::INTEGER * 10 + IN_SEMESTRE_CURSO::INTEGER <= c.nu_corte
              THEN 'concluinte' ELSE 'quartanista' END
FROM bruto.enade_arq3 a
JOIN tratado.corte_concluinte c
  ON c.nu_ano = a.NU_ANO::INTEGER AND c.co_curso = a.CO_CURSO::INTEGER
LEFT JOIN tratado.fato_inscricao i     -- existe concluinte no curso?
  ON i.nu_ano = c.nu_ano AND i.co_curso = c.co_curso AND i.tp_inscricao = 1;
""")

for ano in (2025, 2026):          # ARQ4 = perguntas 18 a 58; ARQ7 a ARQ23 = perguntas 1 a 17
    for n in (4, *range(7, 24)):
        con.execute(f"""INSERT INTO tratado.fato_questionario
            SELECT NU_ANO::INTEGER, CO_CURSO::INTEGER, pergunta, coalesce(resposta, '.'), count(*)
            FROM (SELECT * FROM {ler(ano, n)})
                 UNPIVOT INCLUDE NULLS (resposta FOR pergunta IN (COLUMNS('^QE_I')))
            GROUP BY ALL""")

falhas = con.execute("SELECT teste, falhas FROM qualidade.testes WHERE NOT passou").fetchall()
if falhas:
    sys.exit(f"Testes reprovados: {falhas}")
con.close()
provisorio.replace(banco)      # só substitui o banco bom se tudo passou
print("Carga concluída; todos os testes passaram.")
```

### Oito consultas úteis

As oito rodaram sobre os dados reais.

**1. Em que tipo de instituição está o problema?** Compara a taxa dos alunos (ponderada) com a média simples dos cursos.

```sql
SELECT tp_rede, no_categoria,
       count(*)                                                 AS cursos,
       sum(qt_participantes)                                    AS alunos,
       round(100.0 * sum(qt_proficientes) / sum(qt_participantes), 1) AS pc_alunos,
       round(100 * avg(pc_proficientes), 1)                     AS pc_medio_dos_cursos,
       count(*) FILTER (WHERE co_conceito <= 2)                 AS cursos_conceito_1_2
FROM analise.painel_curso
WHERE nu_ano = 2026 AND pc_proficientes IS NOT NULL
GROUP BY tp_rede, no_categoria
ORDER BY pc_alunos;
```

**2. Como o curso se posiciona no estado e no país?** Funções de janela com partições diferentes.

```sql
SELECT sg_uf, sg_ies, no_municipio, qt_participantes,
       round(100 * pc_proficientes, 1)                                      AS pc,
       rank() OVER (PARTITION BY sg_uf ORDER BY pc_proficientes DESC)       AS posicao_uf,
       count(*) OVER (PARTITION BY sg_uf)                                   AS cursos_na_uf,
       round(100 * percent_rank() OVER (ORDER BY pc_proficientes), 0)       AS percentil_brasil,
       nivel_resultado
FROM analise.painel_curso
WHERE nu_ano = 2026 AND pc_proficientes IS NOT NULL AND qt_participantes >= 20
ORDER BY sg_uf, posicao_uf;
```

**3. Quantos alunos separam o curso do conceito 3?** Útil para priorizar apoio pedagógico.

```sql
WITH faltam AS (
    SELECT sg_ies, no_municipio, sg_uf, co_conceito, qt_participantes, qt_proficientes,
           ceil(0.60::DECIMAL(3,2) * qt_participantes)::INTEGER - qt_proficientes AS alunos_para_conceito_3
    FROM analise.painel_curso
    WHERE nu_ano = 2026 AND co_conceito <= 2
)
SELECT *, round(100.0 * alunos_para_conceito_3 / qt_participantes, 1) AS pc_da_turma
FROM faltam
ORDER BY alunos_para_conceito_3, qt_participantes;
```

**4. Qual a área mais fraca de cada curso?** Mede a distância para o país, porque as áreas têm dificuldades diferentes. Só usa cursos em que a separação dos concluintes é confiável.

```sql
WITH nacional AS (
    SELECT nu_ano, nr_area, sum(qt_acertos)::DOUBLE / sum(qt_itens_possiveis) AS pc_brasil
    FROM analise.resultado_area
    WHERE tp_grupo = 'concluinte'
    GROUP BY nu_ano, nr_area
), diferenca AS (
    SELECT a.nu_ano, a.co_curso, a.no_area, a.pc_acerto, a.pc_acerto - n.pc_brasil AS dif,
           row_number() OVER (PARTITION BY a.nu_ano, a.co_curso
                              ORDER BY a.pc_acerto - n.pc_brasil) AS ordem
    FROM analise.resultado_area a
    JOIN nacional n USING (nu_ano, nr_area)
    WHERE a.tp_grupo = 'concluinte'
)
SELECT p.sg_ies, p.no_municipio, p.sg_uf, d.no_area AS area_mais_fraca,
       round(100 * d.pc_acerto, 1) AS pc_acerto,
       round(100 * d.dif, 1)       AS pontos_vs_brasil,
       p.nivel_area
FROM diferenca d
JOIN analise.painel_curso p USING (nu_ano, co_curso)
WHERE d.ordem = 1 AND d.nu_ano = 2026 AND p.nivel_area <> 'oculto'
ORDER BY pontos_vs_brasil;
```

**5. Quem mudou de 2025 para 2026 além do ruído?** Só destaca quando os intervalos não se cruzam. É triagem, não prova de melhora.

```sql
WITH serie AS (
    SELECT co_curso, nu_ano, sg_ies, no_municipio, qt_participantes, pc_proficientes,
           pc_ic_inferior, pc_ic_superior,
           lag(nu_ano)          OVER w AS ano_anterior,
           lag(pc_proficientes) OVER w AS pc_anterior,
           lag(pc_ic_inferior)  OVER w AS inf_anterior,
           lag(pc_ic_superior)  OVER w AS sup_anterior
    FROM analise.painel_curso
    WINDOW w AS (PARTITION BY co_curso ORDER BY nu_ano)
)
SELECT sg_ies, no_municipio, qt_participantes,
       round(100 * pc_anterior, 1)                     AS pc_2025,
       round(100 * pc_proficientes, 1)                 AS pc_2026,
       round(100 * (pc_proficientes - pc_anterior), 1) AS variacao_pontos,
       CASE WHEN pc_ic_inferior > sup_anterior THEN 'subiu'
            WHEN pc_ic_superior < inf_anterior THEN 'caiu'
            ELSE 'sem mudança clara' END               AS leitura
FROM serie
WHERE nu_ano = 2026 AND ano_anterior = 2025
  AND pc_proficientes IS NOT NULL AND pc_anterior IS NOT NULL
ORDER BY variacao_pontos DESC;
```

**6. Quem vai melhor ou pior que cursos parecidos?** Pares são da mesma rede e de tamanho semelhante.

```sql
WITH faixa AS (
    SELECT *, ntile(3) OVER (PARTITION BY tp_rede ORDER BY qt_participantes, co_curso) AS faixa_tamanho
    FROM analise.painel_curso
    WHERE nu_ano = 2026 AND qt_participantes >= 20 AND pc_proficientes IS NOT NULL
), pares AS (
    SELECT tp_rede, faixa_tamanho, count(*) AS cursos_no_grupo,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY pc_proficientes) AS mediana
    FROM faixa
    GROUP BY tp_rede, faixa_tamanho
)
SELECT f.sg_ies, f.no_municipio, f.tp_rede, f.faixa_tamanho, p.cursos_no_grupo,
       round(100 * f.pc_proficientes, 1)               AS pc,
       round(100 * (f.pc_proficientes - p.mediana), 1) AS pontos_vs_pares
FROM faixa f
JOIN pares p USING (tp_rede, faixa_tamanho)
ORDER BY pontos_vs_pares DESC;
```

**7. Em quantas instituições se concentram os não proficientes?** Curva de Pareto com soma acumulada.

```sql
WITH ies AS (
    SELECT co_ies, any_value(sg_ies) AS sg_ies,
           sum(qt_participantes - qt_proficientes) AS nao_proficientes
    FROM analise.painel_curso
    WHERE nu_ano = 2026 AND pc_proficientes IS NOT NULL
    GROUP BY co_ies
), acumulado AS (
    SELECT *, row_number() OVER (ORDER BY nao_proficientes DESC, co_ies) AS posicao,
           sum(nao_proficientes) OVER (ORDER BY nao_proficientes DESC, co_ies)::DOUBLE
             / sum(nao_proficientes) OVER () AS pc_acumulado
    FROM ies
)
SELECT posicao, sg_ies, nao_proficientes, round(100 * pc_acumulado, 1) AS pc_acumulado
FROM acumulado
ORDER BY posicao;
```

**8. A renda da turma acompanha o resultado?** Usa 2025, em que os questionários são só de concluintes. É relação entre cursos, não entre alunos, e não prova causa.

```sql
WITH renda AS (
    SELECT nu_ano, co_curso,
           sum(qt_respostas) FILTER (WHERE co_resposta IN ('F', 'G'))::DOUBLE
             / sum(qt_respostas) AS pc_renda_alta          -- acima de 10 salários mínimos
    FROM tratado.fato_questionario
    WHERE co_pergunta = 'QE_I09' AND co_resposta <> '.' AND nu_ano = 2025
    GROUP BY nu_ano, co_curso
)
SELECT p.tp_rede, count(*) AS cursos,
       round(100 * avg(coalesce(r.pc_renda_alta, 0)), 1)                   AS pc_medio_renda_alta,
       round(corr(coalesce(r.pc_renda_alta, 0), p.pc_proficientes), 2)     AS correlacao
FROM renda r
JOIN analise.painel_curso p USING (nu_ano, co_curso)
WHERE p.qt_participantes >= 20
GROUP BY p.tp_rede
ORDER BY cursos DESC;
```

### O que as consultas mostraram e como não errar na leitura

- **1:** em 2026, 66,7% dos alunos de privadas com fins lucrativos foram proficientes, contra 89,0% nas estaduais. Isso descreve grupos; não prova que a categoria causa a diferença.
- **2:** é exercício de janela e uso interno. O painel não deve publicar posições, como recomenda [estatistica.md](estatistica.md).
- **3:** 58 cursos têm conceito 1 ou 2. Em vários falta um só aluno para o conceito 3, sinal de que a faixa muda por muito pouco.
- **4:** a "área mais fraca" sempre existe, mesmo quando a distância é ruído. Só destaque diferenças grandes e testadas.
- **5:** 46 cursos subiram, 7 caíram e 277 não mudaram com clareza. São 330 comparações, com público diferente e fontes diferentes.
- **7:** 56 de 294 instituições concentram metade dos não proficientes. Instituições grandes aparecem antes por terem mais alunos.
- **8:** a correlação entre renda e resultado é fraca a moderada (0,33 nas privadas e 0,16 nas públicas).

### Gerar os arquivos do painel

```python
for visao in ("painel_curso", "resultado_area"):
    con.execute(f"COPY (SELECT * FROM analise.{visao}) TO '{visao}.parquet' (FORMAT parquet)")
```

Filtre `resultado_area` por `tp_grupo = 'concluinte'` e por `nivel_area <> 'oculto'` antes de publicar. Não publique `prova_anonima`: o painel não precisa dela.

## 4. Qualidade

`qualidade.testes` tem 27 testes, e todos passaram:

| Tipo | O que verifica |
|---|---|
| Contagens | 39.794 e 57.880 linhas nos ARQ1 e ARQ3; 351 e 388 cursos; 39.256 e 55.118 provas com nota |
| Planilha oficial | 352 cursos, 27.440 inscritos, 26.796 participantes, 19.669 proficientes |
| Unicidade | código de curso não se repete na planilha; cadastro do curso não diverge no ARQ1 |
| Domínios | presença, tipo de inscrição, nota de 0 a 100 e conceito de 1 a 5, por `CHECK` no esquema |
| Coerência | ausente não tem nota; soma das áreas igual aos acertos do vetor; itens somam `NU_ITEM`; município dentro da UF |
| Reconciliação | inscritos do ARQ1 iguais aos da planilha em 352 cursos; ARQ1 e ARQ3 com o mesmo total por curso; percentual e conceito coerentes |

As faixas de conceito testadas (40%, 60%, 75% e 90%) reproduzem os 342 conceitos divulgados.

Também provoquei erros para ver se os testes pegam: linha repetida, curso repetido, conceito trocado e item por área errado foram detectados. Curso inexistente e tipo de inscrição inválido foram bloqueados pelo esquema.

**Duas armadilhas dos arquivos:**
- Ausentes e eliminados têm acertos iguais a **zero**, não vazios. Filtre por quem tem nota.
- Há 6 presentes sem nota nem vetor (1 em 2025 e 5 em 2026), provavelmente por sigilo: o manual prevê omitir resultados quando há menos de dois válidos no curso e tipo de inscrição.

**Quando o Inep republicar um arquivo**, a contagem esperada vai falhar. É intencional: confira o histórico do manual e só então atualize `qualidade.contagem_esperada`.

### Vale a pena usar dbt?

**Sim, mas na segunda etapa.** São poucas tabelas e a carga leva segundos. Começar com dbt esconderia o SQL que você precisa aprender. Depois, ele acrescenta três coisas que contam em entrevista: dependências entre modelos, documentação e testes padronizados.

- O [dbt-duckdb](https://github.com/duckdb/dbt-duckdb) é gratuito (Apache-2.0). A versão mais recente no PyPI é a 1.12.0, de 14/12/2026.
- O dbt já traz os testes [`unique`, `not_null`, `accepted_values` e `relationships`](https://docs.getdbt.com/docs/build/data-tests). As reconciliações virariam testes próprios em SQL.
- Não testei o dbt neste projeto.

## 5. Trilha de estudo

Sugestão de 6 semanas, com 4 a 5 horas por semana. É uma estimativa para quem está começando.

| Semana | Aprender | Fazer no projeto | Material gratuito |
|---|---|---|---|
| 1 | `SELECT`, `WHERE`, `ORDER BY` | Listar os cursos do seu estado em `analise.painel_curso` | [SQLBolt](https://sqlbolt.com/) (inglês, no navegador) ou [Curso em Vídeo: MySQL](https://www.cursoemvideo.com/curso/mysql/) (português; aulas grátis, certificado pago) |
| 2 | `GROUP BY`, `HAVING`, `CASE` | Refazer a consulta 1 sem olhar | [Select Star SQL](https://selectstarsql.com/) (inglês) |
| 3 | `JOIN`, chaves, granularidade | Explicar por que `prova_anonima` não tem chave | [PostgreSQL Exercises](https://pgexercises.com/) (inglês) |
| 4 | CTE e funções de janela | Refazer as consultas 4 e 5 | [Kaggle: Advanced SQL](https://www.kaggle.com/learn/advanced-sql) e [funções de janela no DuckDB](https://duckdb.org/docs/2.0/sql/functions/window_functions) (inglês) |
| 5 | Fatos, dimensões, histórico | Desenhar o modelo de memória e comparar | [Técnicas do Kimball Group](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/) (inglês) |
| 6 | Testes e transformação | Criar um teste novo e depois migrar uma visão para dbt | [dbt Fundamentals](https://learn.getdbt.com/courses/dbt-fundamentals) (inglês; confirme a gratuidade ao se inscrever) |

Os cursos de MySQL e os exercícios de PostgreSQL têm pequenas diferenças de sintaxe em relação ao DuckDB.

**Para saber se aprendeu,** responda em voz alta: qual é a granularidade desta tabela? O que acontece com o total se eu fizer este `JOIN`? Por que a média dos cursos difere da taxa dos alunos? São perguntas comuns em entrevista.

## 6. O que foi testado

**Testado** com DuckDB 2.0.1 e os dados reais, em pasta temporária: esquema, carga, 27 testes, quatro erros provocados, oito consultas, exportação para Parquet e abertura do arquivo na versão 1.4.4.

**Não testado:** SQLite, PostgreSQL, Supabase, Neon, BigQuery, dbt, KNIME, Power BI e o painel publicado. O esquema usa recursos do DuckDB (`GROUP BY ALL`, `//`, `arg_min` na carga) e precisará de ajustes para PostgreSQL.

**Lacunas:**
- Falta a planilha oficial de conceito de 2025. Sem ela, 2025 é calculado e não tem conceito.
- 36 cursos de 2026 só têm 4º ano e não estão na planilha: ficam sem nome de instituição e município. O mesmo vale para todos os cursos de 2025. O dicionário traz os nomes dos municípios; os das instituições podem vir do cadastro e-MEC.
- `bruto.arquivo_fonte` existe, mas a carga não a preenche. Ela serve para guardar endereço, data e código de verificação de cada download.
- Os arquivos do público geral e os parâmetros dos itens não entraram no modelo.
- Não encontrei um ranking atual e confiável de bancos pedidos em vagas no Brasil. A coluna sobre currículo é avaliação minha.

## 7. Residência (Enare)
Dois fatos e duas dimensões, sem relação com `dCurso`: é outra seleção, para quem já se formou.

| Tabela | Uma linha é |
|---|---|
| `fNotaResidencia` | Instituição, local de prática, tipo e especialidade em 2025/2026. `situacao` explica toda nota vazia |
| `fVagasEnare` | Um programa do mapa de vagas 2026/2027. A fonte repete programas iguais (ênfases); `id` os separa |
| `dHospital` | Nome do hospital com a cidade (`hospital_local`), que é a chave |
| `dEspecialidade` | Especialidade das duas edições |

Os dois fatos nunca se ligam entre si: o filtro passa pelas dimensões. Assim, um hospital que só existe em uma edição continua na lista.
