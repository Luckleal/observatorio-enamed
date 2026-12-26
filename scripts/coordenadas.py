"""Liga cada curso à sede do seu município (IBGE, Localidades do Brasil 2022).
Gera powerbi/dados/coordenadas.csv. O ponto é a sede do município, não o endereço do curso."""
import csv, pathlib, sqlite3, tempfile, zipfile
import duckdb
RAIZ = pathlib.Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory() as t:
    with zipfile.ZipFile(RAIZ/"dados/brutos/ibge/Localidades_Brasil_2022_gpkg.zip") as z:
        g = z.extract(next(n for n in z.namelist() if n.endswith(".gpkg")), t)
    c = sqlite3.connect(g)
    sedes = c.execute("""select CD_MUN, NM_MUN, SIGLA_UF, LAT_LOCALIDADE, LONG_LOCALIDADE from BR_localidades_2022
                         where SCT_LOCALIDADE in ('Sede Municipal','Capital Estadual','Capital Federal') or CD_LOCALIDADE = CD_MUN""").fetchall()
    print("categorias:", c.execute("select CT_LOCALIDADE, SCT_LOCALIDADE, count(*) from BR_localidades_2022 group by 1,2 order by 3 desc limit 25").fetchall())
    c.close()
por = {}
for cod, nome, uf, la, lo in sedes: por.setdefault(int(cod), set()).add((nome, uf, round(float(la), 5), round(float(lo), 5)))
print("municípios com sede:", len(por), "| com mais de um ponto:", {k: v for k, v in por.items() if len(v) > 1})
db = duckdb.connect(str(RAIZ/"dados/observatorio.duckdb"), read_only=True)
cursos = db.execute("select co_curso, co_municipio, no_municipio, sg_uf from bruto.conceito order by try_cast(co_curso as int)").fetchall()
falta, difere, linhas = [], [], []
for cc, cm, nome, uf in cursos:
    p = por.get(int(cm))
    if not p or len(p) > 1: falta.append((cc, cm, nome, uf)); continue
    n, u, la, lo = next(iter(p))
    if u != uf or n.casefold() != nome.casefold(): difere.append((cc, nome, uf, n, u))
    linhas.append((int(cc), la, lo))
print("cursos:", len(cursos), "ligados:", len(linhas), "sem ponto:", falta[:8], "nome ou UF diferente:", difere[:8])
assert all(-34 < la < 5.5 and -74.1 < lo < -34 for _, la, lo in linhas), "coordenada fora do Brasil"
assert not falta and len({l[0] for l in linhas}) == len(cursos)
with open(RAIZ/"powerbi/dados/coordenadas.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(("co_curso", "latitude", "longitude")); w.writerows(linhas)
print("ok:", [l for l in linhas if l[0] == 389])
