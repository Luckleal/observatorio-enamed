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

linhas = []
for arquivo in ("conceito_enade_medicina_2025.xlsx", "conceito_enamed_2026.xlsx"):
    aba = openpyxl.load_workbook(raiz / "dados/brutos/conceito" / arquivo,
                                 read_only=True, data_only=True).worksheets[0]
    linhas += [[None if v is None else str(v) for v in l[:20]]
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
