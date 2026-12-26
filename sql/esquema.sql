-- Observatório Enamed: esquema do banco (DuckDB 2.0)
-- Camadas: bruto (cópia fiel) -> tratado (limpo, tipado) -> analise (visões para o painel)
--
-- REGRA PRINCIPAL: não existe chave de aluno. O Inep embaralha a ordem de cada
-- arquivo; duas linhas na mesma posição em arquivos diferentes são pessoas
-- diferentes. Arquivos só se encontram depois de agregados por (nu_ano, co_curso).
--
-- Uso: criar um arquivo .duckdb novo, executar este script e depois a carga
-- descrita em docs/pesquisa/banco.md. A cada atualização, reconstrua do zero.

CREATE SCHEMA bruto;
CREATE SCHEMA tratado;
CREATE SCHEMA analise;
CREATE SCHEMA qualidade;

-- ============================================================ 1. BRUTO
-- Tudo em texto, com os nomes originais. A conversão acontece na camada tratado.

CREATE TABLE bruto.arquivo_fonte (          -- procedência de cada arquivo baixado
    caminho       VARCHAR PRIMARY KEY,
    nu_ano        INTEGER NOT NULL,
    url_origem    VARCHAR,
    sha256        VARCHAR,
    baixado_em    TIMESTAMP,
    versao_fonte  VARCHAR                   -- ex.: 'Versão original', 'Retificação 1'
);

CREATE TABLE bruto.enade_arq1 (             -- uma linha por inscrito, sem identificação
    NU_ANO VARCHAR, TP_INSCRICAO VARCHAR, CO_CURSO VARCHAR, CO_IES VARCHAR,
    CO_CATEGAD VARCHAR, CO_ORGACAD VARCHAR, CO_GRUPO VARCHAR,
    CO_MUNIC_CURSO VARCHAR, CO_UF_CURSO VARCHAR, CO_REGIAO_CURSO VARCHAR
);

CREATE TABLE bruto.enade_arq3 (             -- colunas de uso analítico, 2025 e 2026
    NU_ANO VARCHAR, CO_CURSO VARCHAR,
    IN_REAPLICACAO VARCHAR,                 -- só existe a partir de 2026
    CO_CADERNO VARCHAR, NU_ITEM VARCHAR, NU_ITEM_Z VARCHAR, NU_ITEM_X VARCHAR,
    DS_VT_ACE_OBJ VARCHAR, TP_PRES VARCHAR, PROFICIENCIA VARCHAR, NT_GER VARCHAR,
    QT_ACERTO_AREA_1 VARCHAR, QT_ACERTO_AREA_2 VARCHAR, QT_ACERTO_AREA_3 VARCHAR,
    QT_ACERTO_AREA_4 VARCHAR, QT_ACERTO_AREA_5 VARCHAR,
    QT_ACERTO_AREA_6 VARCHAR, QT_ACERTO_AREA_7 VARCHAR,   -- só a partir de 2026
    NU_ANO_CURSO VARCHAR, IN_SEMESTRE_CURSO VARCHAR
);

CREATE TABLE bruto.conceito (               -- planilha oficial, uma linha por curso
    nu_ano VARCHAR, co_area VARCHAR, no_area VARCHAR, no_grau VARCHAR,
    co_ies VARCHAR, no_ies VARCHAR, sg_ies VARCHAR, no_organizacao VARCHAR,
    no_categoria VARCHAR, co_curso VARCHAR, co_modalidade VARCHAR,
    co_municipio VARCHAR, no_municipio VARCHAR, sg_uf VARCHAR,
    qt_inscritos VARCHAR, qt_participantes VARCHAR, qt_proficientes VARCHAR,
    pc_proficientes VARCHAR, co_conceito VARCHAR, in_cebas VARCHAR
);

-- ============================================================ 2. TRATADO
-- ---------- Dimensões

CREATE TABLE tratado.dim_edicao (
    nu_ano          INTEGER PRIMARY KEY,
    qt_areas        INTEGER NOT NULL,
    tem_quartanista BOOLEAN NOT NULL,       -- ARQ3 mistura 4º ano e concluintes?
    tem_conceito_carregado BOOLEAN NOT NULL,
    observacao      VARCHAR
);
INSERT INTO tratado.dim_edicao VALUES
 (2025, 5, FALSE, TRUE,  'Planilha oficial de 07/07/2026; 2 cursos com resultado suspenso por decisão judicial'),
 (2026, 7, TRUE,  TRUE,  'Nota equalizada com 2025; ARQ3 não informa o tipo de inscrição');

CREATE TABLE tratado.dim_categoria (
    co_categoria INTEGER PRIMARY KEY,
    no_categoria VARCHAR NOT NULL,
    tp_rede      VARCHAR NOT NULL CHECK (tp_rede IN ('Pública','Privada','Especial'))
);
INSERT INTO tratado.dim_categoria VALUES
 (1,'Pública Federal','Pública'), (2,'Pública Estadual','Pública'),
 (3,'Pública Municipal','Pública'), (4,'Privada com fins lucrativos','Privada'),
 (5,'Privada sem fins lucrativos','Privada'), (7,'Especial','Especial'),
 (8,'Comunitária/Confessional','Privada');  -- agrupamento em rede é escolha do projeto

CREATE TABLE tratado.dim_organizacao (
    co_organizacao INTEGER PRIMARY KEY, no_organizacao VARCHAR NOT NULL
);
INSERT INTO tratado.dim_organizacao VALUES
 (10020,'Centro Universitário'), (10022,'Faculdade'), (10028,'Universidade');

CREATE TABLE tratado.dim_uf (
    co_uf INTEGER PRIMARY KEY, sg_uf VARCHAR NOT NULL UNIQUE, no_regiao VARCHAR NOT NULL
);
INSERT INTO tratado.dim_uf VALUES
 (11,'RO','Norte'),(12,'AC','Norte'),(13,'AM','Norte'),(14,'RR','Norte'),(15,'PA','Norte'),
 (16,'AP','Norte'),(17,'TO','Norte'),(21,'MA','Nordeste'),(22,'PI','Nordeste'),(23,'CE','Nordeste'),
 (24,'RN','Nordeste'),(25,'PB','Nordeste'),(26,'PE','Nordeste'),(27,'AL','Nordeste'),(28,'SE','Nordeste'),
 (29,'BA','Nordeste'),(31,'MG','Sudeste'),(32,'ES','Sudeste'),(33,'RJ','Sudeste'),(35,'SP','Sudeste'),
 (41,'PR','Sul'),(42,'SC','Sul'),(43,'RS','Sul'),(50,'MS','Centro-Oeste'),(51,'MT','Centro-Oeste'),
 (52,'GO','Centro-Oeste'),(53,'DF','Centro-Oeste');

CREATE TABLE tratado.dim_curso (            -- só o que não muda
    co_curso INTEGER PRIMARY KEY
);

CREATE TABLE tratado.dim_curso_edicao (     -- foto anual do curso: guarda o histórico
    nu_ano         INTEGER NOT NULL REFERENCES tratado.dim_edicao (nu_ano),
    co_curso       INTEGER NOT NULL REFERENCES tratado.dim_curso (co_curso),
    co_ies         INTEGER NOT NULL,
    no_ies         VARCHAR,                 -- vem da planilha; nulo se o curso não consta nela
    sg_ies         VARCHAR,
    co_categoria   INTEGER NOT NULL REFERENCES tratado.dim_categoria (co_categoria),
    co_organizacao INTEGER NOT NULL REFERENCES tratado.dim_organizacao (co_organizacao),
    co_uf          INTEGER NOT NULL REFERENCES tratado.dim_uf (co_uf),
    co_municipio   INTEGER NOT NULL,
    no_municipio   VARCHAR,
    PRIMARY KEY (nu_ano, co_curso)
);

CREATE TABLE tratado.dim_area_edicao (      -- áreas mudam de número e de sentido por ano
    nu_ano          INTEGER NOT NULL REFERENCES tratado.dim_edicao (nu_ano),
    in_reaplicacao  BOOLEAN NOT NULL,
    nr_area         INTEGER NOT NULL,
    no_area         VARCHAR NOT NULL,
    qt_itens_validos INTEGER NOT NULL CHECK (qt_itens_validos > 0),
    PRIMARY KEY (nu_ano, in_reaplicacao, nr_area)
);
-- Itens válidos por área: INFERIDOS do maior acerto observado (concluintes, 4º ano e
-- público geral). A soma fecha com NU_ITEM: 90 (2025), 94 (2026) e 93 (reaplicação).
-- Não use o "Max" do dicionário: em 2026 ele junta aplicação e reaplicação.
INSERT INTO tratado.dim_area_edicao VALUES
 (2025,FALSE,1,'Clínica Médica',19), (2025,FALSE,2,'Pediatria',18),
 (2025,FALSE,3,'Cirurgia Geral',17), (2025,FALSE,4,'Ginecologia e Obstetrícia',17),
 (2025,FALSE,5,'Medicina da Família e Comunidade/Saúde Coletiva',19),
 (2026,FALSE,1,'Clínica Médica',16), (2026,FALSE,2,'Pediatria',15),
 (2026,FALSE,3,'Cirurgia Geral',14), (2026,FALSE,4,'Ginecologia e Obstetrícia',16),
 (2026,FALSE,5,'Medicina da Família e Comunidade',13),
 (2026,FALSE,6,'Saúde Coletiva',10), (2026,FALSE,7,'Saúde Mental',10),
 (2026,TRUE,1,'Clínica Médica',12),  (2026,TRUE,2,'Pediatria',16),
 (2026,TRUE,3,'Cirurgia Geral',14),  (2026,TRUE,4,'Ginecologia e Obstetrícia',16),
 (2026,TRUE,5,'Medicina da Família e Comunidade',15),
 (2026,TRUE,6,'Saúde Coletiva',10),  (2026,TRUE,7,'Saúde Mental',10);

-- ---------- Fatos

CREATE TABLE tratado.fato_inscricao (       -- grão: ano x curso x tipo de inscrição (ARQ1)
    nu_ano       INTEGER NOT NULL,
    co_curso     INTEGER NOT NULL,
    tp_inscricao INTEGER NOT NULL CHECK (tp_inscricao IN (1, 3)),  -- 1 concluinte, 3 4º ano
    qt_inscritos INTEGER NOT NULL CHECK (qt_inscritos > 0),
    PRIMARY KEY (nu_ano, co_curso, tp_inscricao),
    FOREIGN KEY (nu_ano, co_curso) REFERENCES tratado.dim_curso_edicao (nu_ano, co_curso)
);

CREATE TABLE tratado.fato_conceito_oficial ( -- grão: ano x curso (planilha do Inep)
    nu_ano           INTEGER NOT NULL,
    co_curso         INTEGER NOT NULL,
    qt_inscritos     INTEGER NOT NULL CHECK (qt_inscritos >= 0),
    qt_participantes INTEGER,
    qt_proficientes  INTEGER,
    pc_proficientes  DECIMAL(5,4),
    co_conceito      INTEGER CHECK (co_conceito BETWEEN 1 AND 5),  -- nulo = 'SC' ou suspenso
    CHECK (qt_participantes <= qt_inscritos),
    CHECK (qt_proficientes <= qt_participantes),
    PRIMARY KEY (nu_ano, co_curso),
    FOREIGN KEY (nu_ano, co_curso) REFERENCES tratado.dim_curso_edicao (nu_ano, co_curso)
);

-- Grão: ano x curso. Data de conclusão até a qual a prova é tratada como de concluinte
-- (ano * 10 + semestre). Só o total de inscritos do ARQ1 define o corte; participantes
-- e proficientes oficiais ficam reservados para testar o resultado.
CREATE TABLE tratado.corte_concluinte (
    nu_ano       INTEGER NOT NULL,
    co_curso     INTEGER NOT NULL,
    nu_corte     INTEGER,                   -- nulo quando não há o que separar
    tp_origem    VARCHAR NOT NULL CHECK (tp_origem IN
        ('sem_separacao',                   -- a edição ou o curso só tem um tipo no ARQ1
         'corte_padrao',                    -- 2027/1 acerta o total
         'corte_do_curso',                  -- outra data acerta o total
         'corte_aproximado',                -- erra até 3 pessoas e 3%
         'corte_padrao_sem_ajuste')),       -- 2027/1 não acerta e nada melhor serve
    PRIMARY KEY (nu_ano, co_curso),
    FOREIGN KEY (nu_ano, co_curso) REFERENCES tratado.dim_curso_edicao (nu_ano, co_curso)
);

-- Grão: uma prova anônima do ARQ3. SEM chave primária, de propósito: não há
-- identificador, e um número de linha convidaria a cruzamentos inválidos.
CREATE TABLE tratado.prova_anonima (
    nu_ano          INTEGER NOT NULL,
    co_curso        INTEGER NOT NULL,
    in_reaplicacao  BOOLEAN NOT NULL,
    tp_presenca     INTEGER NOT NULL CHECK (tp_presenca IN (222, 334, 555)),
    vl_proficiencia DECIMAL(6,3),
    vl_nota         DECIMAL(6,3) CHECK (vl_nota BETWEEN 0 AND 100),
    qt_acerto_1 INTEGER, qt_acerto_2 INTEGER, qt_acerto_3 INTEGER, qt_acerto_4 INTEGER,
    qt_acerto_5 INTEGER, qt_acerto_6 INTEGER, qt_acerto_7 INTEGER,
    nu_ano_conclusao INTEGER,
    nu_sem_conclusao INTEGER,
    tp_grupo        VARCHAR NOT NULL        -- estimado, salvo quando 'sem_separacao'
                    CHECK (tp_grupo IN ('concluinte','quartanista')),
    FOREIGN KEY (nu_ano, co_curso) REFERENCES tratado.dim_curso_edicao (nu_ano, co_curso)
);

-- Grão: ano x curso x pergunta x resposta. Só contagens. Em 2026 junta concluintes
-- e 4º ano, sem separação possível. Perguntas 04 e 16 aceitam várias respostas.
CREATE TABLE tratado.fato_questionario (
    nu_ano      INTEGER NOT NULL,
    co_curso    INTEGER NOT NULL,
    co_pergunta VARCHAR NOT NULL,           -- 'QE_I01' a 'QE_I58'
    co_resposta VARCHAR NOT NULL,           -- '.' = sem resposta
    qt_respostas INTEGER NOT NULL CHECK (qt_respostas > 0),
    PRIMARY KEY (nu_ano, co_curso, co_pergunta, co_resposta),
    FOREIGN KEY (nu_ano, co_curso) REFERENCES tratado.dim_curso_edicao (nu_ano, co_curso)
);

-- ============================================================ 3. ANÁLISE

-- Desempenho recalculado dos microdados. Grão: ano x curso x grupo.
CREATE VIEW analise.resultado_microdados AS
SELECT nu_ano, co_curso, tp_grupo,
       count(*)                                       AS qt_inscritos,
       count(*) FILTER (WHERE tp_presenca = 555)      AS qt_participantes,
       count(vl_nota)                                 AS qt_com_nota,
       count(*) FILTER (WHERE vl_nota >= 60)          AS qt_proficientes,
       avg(vl_nota)                                   AS vl_nota_media,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY vl_nota) AS vl_nota_mediana,
       stddev_samp(vl_nota)                           AS vl_nota_desvio
FROM tratado.prova_anonima
GROUP BY nu_ano, co_curso, tp_grupo;

-- Acerto por área. Grão: ano x curso x grupo x área. Só quem tem nota, sem a
-- reaplicação, que é outra prova. Compare com a média nacional da mesma área e ano.
CREATE VIEW analise.resultado_area AS
WITH acertos AS (
    SELECT p.nu_ano, p.co_curso, p.tp_grupo, p.in_reaplicacao, a.nr_area, a.no_area,
           a.qt_itens_validos,
           CASE a.nr_area WHEN 1 THEN qt_acerto_1 WHEN 2 THEN qt_acerto_2
                WHEN 3 THEN qt_acerto_3 WHEN 4 THEN qt_acerto_4 WHEN 5 THEN qt_acerto_5
                WHEN 6 THEN qt_acerto_6 WHEN 7 THEN qt_acerto_7 END AS qt_acertos
    FROM tratado.prova_anonima p
    JOIN tratado.dim_area_edicao a
      ON a.nu_ano = p.nu_ano AND a.in_reaplicacao = p.in_reaplicacao
    WHERE p.vl_nota IS NOT NULL AND NOT p.in_reaplicacao
)
SELECT nu_ano, co_curso, tp_grupo, nr_area, no_area,
       count(qt_acertos)                                  AS qt_provas,
       sum(qt_acertos)                                    AS qt_acertos,
       sum(qt_itens_validos)                              AS qt_itens_possiveis,
       sum(qt_acertos)::DOUBLE / sum(qt_itens_validos)    AS pc_acerto
FROM acertos
GROUP BY nu_ano, co_curso, tp_grupo, nr_area, no_area;

-- Resultado de concluintes para o painel: planilha oficial quando existe; senão,
-- microdados. A coluna tp_fonte precisa aparecer no painel. Grão: ano x curso.
CREATE VIEW analise.resultado_curso AS
SELECT d.nu_ano, d.co_curso,
       CASE WHEN e.tem_conceito_carregado THEN 'oficial' ELSE 'calculado' END AS tp_fonte,
       CASE WHEN e.tem_conceito_carregado THEN o.qt_inscritos ELSE m.qt_inscritos END AS qt_inscritos,
       CASE WHEN e.tem_conceito_carregado THEN o.qt_participantes ELSE m.qt_com_nota END AS qt_participantes,
       CASE WHEN e.tem_conceito_carregado THEN o.qt_proficientes ELSE m.qt_proficientes END AS qt_proficientes,
       CASE WHEN e.tem_conceito_carregado THEN o.qt_proficientes::DOUBLE / nullif(o.qt_participantes, 0)
            ELSE m.qt_proficientes::DOUBLE / nullif(m.qt_com_nota, 0) END AS pc_proficientes,
       o.co_conceito                                      -- só o oficial; nunca calculado
FROM tratado.dim_curso_edicao d
JOIN tratado.dim_edicao e USING (nu_ano)
LEFT JOIN tratado.fato_conceito_oficial o USING (nu_ano, co_curso)
LEFT JOIN analise.resultado_microdados m
       ON m.nu_ano = d.nu_ano AND m.co_curso = d.co_curso AND m.tp_grupo = 'concluinte'
WHERE o.co_curso IS NOT NULL OR NOT e.tem_conceito_carregado;

-- Dois níveis de confiança, porque são duas perguntas diferentes:
--   nivel_resultado: o percentual de proficientes é estável? (tamanho e presença)
--   nivel_area: as notas por área são mesmo dos concluintes? (reconciliação;
--   mesma regra de docs/pesquisa/estatistica.md; 'oculto' = não exibir as áreas)
-- Todos os limites são escolhas do projeto, não regra do Inep.
CREATE VIEW analise.confiabilidade_curso AS
WITH base AS (
    SELECT r.*, m.qt_inscritos AS qt_inscritos_micro, m.qt_participantes AS qt_participantes_micro,
           m.qt_proficientes AS qt_proficientes_micro,
           coalesce(m.qt_com_nota, 0) AS qt_com_nota_micro,
           r.qt_participantes::DOUBLE / nullif(r.qt_inscritos, 0) AS pc_presenca,
           i.qt_inscritos AS qt_inscritos_arq1
    FROM analise.resultado_curso r
    LEFT JOIN analise.resultado_microdados m
           ON m.nu_ano = r.nu_ano AND m.co_curso = r.co_curso AND m.tp_grupo = 'concluinte'
    LEFT JOIN tratado.fato_inscricao i
           ON i.nu_ano = r.nu_ano AND i.co_curso = r.co_curso AND i.tp_inscricao = 1
), medida AS (
    SELECT *,
           greatest(                        -- maior diferença, em pessoas, nos três totais
               abs(coalesce(qt_inscritos_micro, 0) - qt_inscritos_arq1),
               abs(coalesce(qt_participantes_micro, 0) - qt_participantes),
               abs(coalesce(qt_proficientes_micro, 0) - qt_proficientes)
           ) AS qt_divergencia,
           -- intervalo de Wilson, 95%
           (pc_proficientes + 1.9208 / qt_participantes) / (1 + 3.8416 / qt_participantes) AS centro,
           1.96 * sqrt(pc_proficientes * (1 - pc_proficientes) / qt_participantes
                       + 0.9604 / (qt_participantes * qt_participantes))
                / (1 + 3.8416 / qt_participantes) AS margem
    FROM base
)
SELECT nu_ano, co_curso, tp_fonte, qt_inscritos, qt_participantes, pc_presenca,
       pc_proficientes, centro - margem AS pc_ic_inferior, centro + margem AS pc_ic_superior,
       qt_divergencia,
       CASE WHEN pc_proficientes IS NULL THEN 'sem resultado'
            WHEN qt_participantes >= 50 AND pc_presenca >= 0.90 THEN 'alta'
            WHEN qt_participantes >= 20 THEN 'média'
            ELSE 'baixa' END AS nivel_resultado,
       CASE WHEN pc_proficientes IS NULL OR qt_com_nota_micro = 0 THEN 'oculto'
            WHEN qt_divergencia = 0 AND qt_participantes >= 30 THEN 'alta'
            WHEN qt_participantes >= 20 AND qt_divergencia <= 3
             AND qt_divergencia <= 0.03 * qt_inscritos THEN 'média'
            ELSE 'oculto' END AS nivel_area
FROM medida;

-- Visão larga que o painel consome. Grão: ano x curso.
CREATE VIEW analise.painel_curso AS
SELECT r.*, d.co_ies, d.no_ies, coalesce(d.sg_ies, d.no_ies) AS sg_ies, d.no_municipio, u.sg_uf, u.no_regiao,
       c.no_categoria, c.tp_rede, g.no_organizacao,
       f.pc_ic_inferior, f.pc_ic_superior, f.nivel_resultado, f.nivel_area
FROM analise.resultado_curso r
JOIN tratado.dim_curso_edicao d USING (nu_ano, co_curso)
JOIN tratado.dim_uf u USING (co_uf)
JOIN tratado.dim_categoria c USING (co_categoria)
JOIN tratado.dim_organizacao g USING (co_organizacao)
JOIN analise.confiabilidade_curso f USING (nu_ano, co_curso);

-- ============================================================ 4. QUALIDADE

CREATE TABLE qualidade.contagem_esperada (  -- conferida nos arquivos em 24/12/2026
    nu_ano INTEGER, medida VARCHAR, valor BIGINT, origem VARCHAR,
    PRIMARY KEY (nu_ano, medida)
);
INSERT INTO qualidade.contagem_esperada VALUES
 (2025,'linhas_arq1',39794,'arquivo'), (2025,'linhas_arq3',39794,'arquivo'),
 (2025,'cursos',351,'arquivo'),        (2025,'provas_com_nota',39256,'arquivo'),
 (2025,'cursos_planilha',351,'planilha'), (2025,'inscritos_planilha',39794,'planilha'),
 (2025,'participantes_planilha',39257,'planilha'), (2025,'proficientes_planilha',26350,'planilha'),
 (2026,'linhas_arq1',57880,'arquivo'), (2026,'linhas_arq3',57880,'arquivo'),
 (2026,'cursos',388,'arquivo'),        (2026,'provas_com_nota',55118,'arquivo'),
 (2026,'cursos_planilha',352,'planilha'), (2026,'inscritos_planilha',27440,'planilha'),
 (2026,'participantes_planilha',26796,'planilha'), (2026,'proficientes_planilha',19669,'planilha');

-- Cada linha é um teste; passou = (falhas = 0).
CREATE VIEW qualidade.testes AS
WITH obtido AS (
    SELECT NU_ANO::INTEGER AS nu_ano, 'linhas_arq1' AS medida, count(*) AS valor FROM bruto.enade_arq1 GROUP BY 1
    UNION ALL SELECT NU_ANO::INTEGER, 'linhas_arq3', count(*) FROM bruto.enade_arq3 GROUP BY 1
    UNION ALL SELECT nu_ano, 'cursos', count(*) FROM tratado.dim_curso_edicao GROUP BY 1
    UNION ALL SELECT nu_ano, 'provas_com_nota', count(vl_nota) FROM tratado.prova_anonima GROUP BY 1
    UNION ALL SELECT nu_ano, 'cursos_planilha', count(*) FROM tratado.fato_conceito_oficial GROUP BY 1
    UNION ALL SELECT nu_ano, 'inscritos_planilha', sum(qt_inscritos) FROM tratado.fato_conceito_oficial GROUP BY 1
    UNION ALL SELECT nu_ano, 'participantes_planilha', sum(qt_participantes) FROM tratado.fato_conceito_oficial GROUP BY 1
    UNION ALL SELECT nu_ano, 'proficientes_planilha', sum(qt_proficientes) FROM tratado.fato_conceito_oficial GROUP BY 1
), t AS (
    SELECT 'contagem ' || e.nu_ano || ' ' || e.medida AS teste,
           CASE WHEN o.valor = e.valor THEN 0 ELSE 1 END AS falhas
    FROM qualidade.contagem_esperada e LEFT JOIN obtido o USING (nu_ano, medida)
    UNION ALL
    SELECT 'curso com cadastro divergente no ARQ1', count(*) FROM (
        SELECT 1 FROM bruto.enade_arq1 GROUP BY NU_ANO, CO_CURSO
        HAVING count(DISTINCT concat_ws('|', CO_IES, CO_CATEGAD, CO_ORGACAD, CO_MUNIC_CURSO, CO_UF_CURSO)) > 1)
    UNION ALL
    SELECT 'código de curso repetido na planilha', count(*) FROM (
        SELECT 1 FROM bruto.conceito GROUP BY nu_ano, co_curso HAVING count(*) > 1)
    UNION ALL
    SELECT 'município fora da UF', count(*) FROM tratado.dim_curso_edicao
     WHERE co_municipio // 100000 <> co_uf
    UNION ALL
    SELECT 'nota para ausente ou eliminado', count(*) FROM tratado.prova_anonima
     WHERE tp_presenca <> 555 AND vl_nota IS NOT NULL
    UNION ALL
    SELECT 'soma das áreas difere dos acertos do vetor', count(*) FROM bruto.enade_arq3
     WHERE TP_PRES = '555' AND QT_ACERTO_AREA_1 IS NOT NULL
       AND length(regexp_replace(DS_VT_ACE_OBJ, '[^1]', '', 'g')) <>
           QT_ACERTO_AREA_1::INTEGER + QT_ACERTO_AREA_2::INTEGER + QT_ACERTO_AREA_3::INTEGER
         + QT_ACERTO_AREA_4::INTEGER + QT_ACERTO_AREA_5::INTEGER
         + coalesce(QT_ACERTO_AREA_6::INTEGER, 0) + coalesce(QT_ACERTO_AREA_7::INTEGER, 0)
    UNION ALL
    SELECT 'itens por área não somam NU_ITEM', count(*) FROM (
        SELECT 1 FROM (SELECT nu_ano, in_reaplicacao, sum(qt_itens_validos) AS s
                       FROM tratado.dim_area_edicao GROUP BY ALL) a
        JOIN (SELECT DISTINCT NU_ANO::INTEGER AS nu_ano, coalesce(IN_REAPLICACAO,'0') = '1' AS in_reaplicacao,
                     NU_ITEM::INTEGER AS n FROM bruto.enade_arq3 WHERE NU_ITEM IS NOT NULL) b
          USING (nu_ano, in_reaplicacao) WHERE a.s <> b.n)
    UNION ALL
    SELECT 'acerto por área acima do total de itens', count(*) FROM analise.resultado_area WHERE pc_acerto > 1
    UNION ALL
    SELECT 'inscritos: ARQ1 difere da planilha', count(*) FROM tratado.fato_conceito_oficial o
      LEFT JOIN tratado.fato_inscricao i
        ON i.nu_ano = o.nu_ano AND i.co_curso = o.co_curso AND i.tp_inscricao = 1
     WHERE i.qt_inscritos IS DISTINCT FROM o.qt_inscritos
    UNION ALL
    SELECT 'percentual oficial difere de proficientes/participantes', count(*)
      FROM tratado.fato_conceito_oficial
     WHERE abs(pc_proficientes - qt_proficientes::DOUBLE / qt_participantes) > 0.00051
    UNION ALL
    SELECT 'conceito difere da faixa do percentual', count(*) FROM tratado.fato_conceito_oficial
     WHERE co_conceito <> CASE WHEN pc_proficientes < 0.40 THEN 1 WHEN pc_proficientes < 0.60 THEN 2
                               WHEN pc_proficientes < 0.75 THEN 3 WHEN pc_proficientes < 0.90 THEN 4 ELSE 5 END
    UNION ALL
    SELECT 'ARQ1 e ARQ3 com totais diferentes no curso', count(*) FROM (
        SELECT nu_ano, co_curso, sum(qt_inscritos) AS n FROM tratado.fato_inscricao GROUP BY ALL) i
      FULL JOIN (SELECT nu_ano, co_curso, count(*) AS n FROM tratado.prova_anonima GROUP BY ALL) p
        USING (nu_ano, co_curso) WHERE i.n IS DISTINCT FROM p.n
)
SELECT teste, falhas, falhas = 0 AS passou FROM t;
