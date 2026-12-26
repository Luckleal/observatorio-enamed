"""Gera os arquivos do painel: só agregados por curso, nunca provas individuais.
Uso: exportar.py BANCO.duckdb PASTA_DESTINO"""
import math, sys
import duckdb, pandas as pd

con = duckdb.connect(sys.argv[1], read_only=True)
destino = sys.argv[2]
cursos = con.execute("SELECT * FROM analise.painel_curso ORDER BY nu_ano, co_curso").df()
for c in ("co_conceito", "qt_participantes", "qt_proficientes"):
    cursos[c] = cursos[c].astype("Int64")

areas = con.execute("""
  SELECT p.co_curso, a.nr_area, a.no_area, count(*) AS n,
         avg(100.0 * v.acertos / a.qt_itens_validos) AS pc,
         stddev_samp(100.0 * v.acertos / a.qt_itens_validos) AS dp
  FROM (SELECT nu_ano, co_curso, in_reaplicacao,
               unnest([1,2,3,4,5,6,7]) AS nr_area,
               unnest([qt_acerto_1,qt_acerto_2,qt_acerto_3,qt_acerto_4,qt_acerto_5,qt_acerto_6,qt_acerto_7]) AS acertos
        FROM tratado.prova_anonima
        WHERE nu_ano=2026 AND tp_grupo='concluinte' AND vl_nota IS NOT NULL AND NOT in_reaplicacao) v
  JOIN tratado.dim_area_edicao a USING (nu_ano, in_reaplicacao, nr_area)
  JOIN analise.confiabilidade_curso p USING (nu_ano, co_curso)
  WHERE p.nivel_area <> 'oculto'
  GROUP BY ALL ORDER BY 1, 2""").df()
nivel = cursos[cursos.nu_ano == 2026].set_index("co_curso").nivel_area
areas["nivel_area"] = areas.co_curso.map(nivel)
alta = areas[areas.nivel_area == "alta"]                       # referência: cursos de confiança alta
ref = alta.assign(s=alta.pc * alta.n).groupby("nr_area").agg(s=("s", "sum"), n=("n", "sum"))
areas["pc_brasil"] = areas.nr_area.map(ref.s / ref.n)
ep = areas.dp / areas.n ** .5
areas["dif"] = areas.pc - areas.pc_brasil
areas["ic_inf"], areas["ic_sup"] = areas.pc - 1.96 * ep, areas.pc + 1.96 * ep
areas["p"] = [math.erfc(abs(z) / 2 ** .5) for z in areas.dif / ep]
ordem = areas.p.rank(method="first")                            # Benjamini-Hochberg, 5%
passa = areas.p <= .05 * ordem / len(areas)
corte = areas.p[passa].max() if passa.any() else -1
sinal = (areas.p <= corte) & (areas.dif.abs() >= 5)
areas["leitura"] = "perto"
areas.loc[sinal & (areas.dif < 0), "leitura"] = "abaixo"
areas.loc[sinal & (areas.dif > 0), "leitura"] = "acima"

assert areas.groupby("co_curso").size().eq(7).all() and cursos.duplicated(["nu_ano", "co_curso"]).sum() == 0
cursos.to_parquet(f"{destino}/cursos.parquet", index=False)
areas.drop(columns=["dp", "p"]).to_parquet(f"{destino}/areas.parquet", index=False)
print(len(cursos), len(areas), areas.leitura.value_counts().to_dict())
print((ref.s / ref.n).round(1).to_dict(), "margem mediana", (1.96 * ep).groupby(areas.nr_area).median().round(1).to_dict())
