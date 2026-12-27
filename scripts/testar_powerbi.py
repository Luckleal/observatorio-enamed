"""Reproduz em Python os passos do Power Query e as medidas e compara com o banco. Não executa o Power BI."""
import json, pathlib, re
import pandas as pd
erros = []
def ok(nome, a, b):
    print("OK  " if a == b else "ERRO", nome, a, b)
    if a != b: erros.append(nome)
P = pathlib.Path("powerbi")
m3 = (P/"consultas/3_fnPlanilhaInep.pq").read_text(encoding="utf-8")
nomes = re.findall(r'"([^"]+)"', re.search(r"NomesNovos = \{(.*?)\}", m3, re.S)[1])
men = {"de", "da", "do", "das", "dos", "e", "em", "a", "o", "para"}
def nome(t):
    p = [w for w in t.strip().lower().split(" ") if w]
    return " ".join(w if i and w in men else w[:1].upper() + w[1:] for i, w in enumerate(p))
def planilha(arquivo):
    x = pd.read_excel(P/"dados"/arquivo, dtype=object, sheet_name=0)
    ok(f"20 nomes para 20 colunas em {arquivo}", len(nomes), x.shape[1])
    x.columns = nomes; x = x[x.co_curso.notna()].copy()
    x["conceito"] = pd.to_numeric(x.conceito.replace("SC", None))
    x["no_ies"] = x.no_ies.map(nome); x["sg_ies"] = x.sg_ies.str.strip()
    x["no_regiao"] = [["Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste"][int(c)//1000000 - 1] for c in x.co_municipio]
    x["tp_rede"] = [("Pública" if c.startswith("Pública") else "Especial" if c == "Especial" else "Privada") for c in x.no_categoria]
    return x
x, r = planilha("conceito_enamed_2026.xlsx"), planilha("conceito_enade_medicina_2025.xlsx")
c = pd.read_parquet("painel/dados/cursos.parquet")
for ano, q in ((2026, x), (2025, r)):
    b = c[c.nu_ano == ano].set_index("co_curso"); y = q.set_index("co_curso").loc[b.index]
    for col in ("no_regiao", "tp_rede", "sg_uf", "no_categoria"):
        ok(f"{ano} {col} igual ao banco", int((y[col].values != b[col].values).sum()), 0)
    for a_, b_ in (("qt_inscritos",)*2, ("qt_participantes",)*2, ("qt_proficientes",)*2, ("conceito", "co_conceito")):
        ok(f"{ano} {a_} igual ao banco", int((pd.to_numeric(y[a_]).fillna(-1).values != b[b_].fillna(-1).astype(float).values).sum()), 0)
a = pd.read_csv(P/"dados/areas_2026.csv")
ok("dCurso", len(set(x.co_curso) | set(r.co_curso)), 363); ok("fResultado", len(x) + len(r), 703); ok("fArea", len(a), 2191)
ok("curso e ano únicos", bool(x.co_curso.is_unique and r.co_curso.is_unique), True)
ok("fArea só com cursos da dimensão", set(a.co_curso) <= set(x.co_curso), True)
ok("dArea com 7 linhas e uma referência cada", len(a[["nr_area", "no_area", "pc_brasil"]].drop_duplicates()), 7)
ok("2026", (int(x.qt_inscritos.sum()), int(x.qt_participantes.sum()), int(x.qt_proficientes.sum())), (27440, 26796, 19669))
ok("com e sem conceito", (int(x.conceito.notna().sum()), int(x.conceito.isna().sum())), (342, 10))
ok("2025", (int(r.qt_participantes.sum()), int(r.qt_proficientes.sum())), (39257, 26350))
ok("2025 com conceito", int(r.conceito.notna().sum()), 348)
k = r[r.qt_proficientes.notna()]; ok("Brasil 2025 x1000", round(1000*int(k.qt_proficientes.sum())/int(k.qt_participantes.sum())), 676)
geo = pd.read_csv(P/"dados/coordenadas.csv"); ok("posição para todos os cursos de 2026", set(geo.co_curso) == set(x.co_curso), True)
v = c[c.qt_proficientes.notna() & (c.qt_participantes.fillna(0) > 0)]; n, p, z = v.qt_participantes.astype(float), v.qt_proficientes.astype(float)/v.qt_participantes.astype(float), 1.959964
meio, raiz, den = p + z*z/(2*n), z*(p*(1-p)/n + z*z/(4*n*n))**.5, 1 + z*z/n
ok("faixa de Wilson igual ao banco", bool((((meio-raiz)/den - v.pc_ic_inferior).abs().max() < 1e-5) and (((meio+raiz)/den - v.pc_ic_superior).abs().max() < 1e-5)), True)
u = v[(v.co_curso == 389) & (v.nu_ano == 2026)].index[0]
ok("UFAM faixa x1000", (round(1000*((meio-raiz)/den)[u]), round(1000*((meio+raiz)/den)[u])), (580, 761))
ok("UFAM Ginecologia x1000", round(1000*a[(a.co_curso == 389) & (a.no_area == "Ginecologia e Obstetrícia")].pc.iloc[0]), 632)
md = (x.qt_proficientes.astype(float)/x.qt_participantes.astype(float)).groupby(x.no_categoria).median()
ok("medianas estadual e federal", (round(1000*md["Pública Estadual"]), round(1000*md["Pública Federal"])), (902, 861))
ok("municípios", len(set(zip(x.no_municipio, x.sg_uf))), 231); ok("só em 2025", len(set(r.co_curso) - set(x.co_curso)), 11)
z = pd.read_csv(P/"dados/residencias_2026.csv", dtype={"nu_cnpj": str})
ok("residências", (len(z), z.nu_cnpj.nunique(), len(z[["no_municipio", "sg_uf"]].drop_duplicates()), int(z.qt_residentes.sum())), (5754, 891, 314, 35513))
ok("programas com bolsista", int((z.qt_residentes > 0).sum()), 4694)
nr = pd.read_csv(P/"dados/notas_residencia.csv")
ok("Enare: programas, instituições, vagas, aprovados, soma das notas", (len(nr), nr.instituicao.nunique(), int(nr.qt_vagas.sum()), int(nr.qt_ocupadas_ampla.sum()), float(nr.nota_corte.sum())), (1952, 208, 7420, 5303, 1436510.0))
ok("Enare: cada linha da tabela é um só programa", int(nr.duplicated(["especialidade", "instituicao", "cenario", "municipio_uf", "tipo"]).sum()), 0)
ok("Enare: sem nota só quando ninguém foi aprovado na ampla", bool(((nr.nota_corte.isna()) == (nr.qt_ocupadas_ampla == 0)).all()), True)
ok("Enare: nenhum dado de pessoa", (list(nr.columns), bool(nr.astype(str).apply(lambda s: s.str.contains(r"\d{12}|\d\d/\d\d/\d{4}")).any().any())),
   ("edicao sg_uf municipio instituicao cenario tipo especialidade qt_vagas qt_vagas_ampla qt_reserva nota_corte qt_ocupadas_ampla situacao corte_bonus municipio_uf hospital hospital_local nota_ultimo qt_convocados ultimo_bonus classificacao_sociedade".split(), False))
ok("Enare: último convocado, programas, soma e convocados", (int(nr.nota_ultimo.notna().sum()), float(nr.nota_ultimo.sum()), int(nr.qt_convocados.sum())), (1062, 788549.0, 4772))
ok("Enare: sem nota do último, os convocados também ficam vazios", bool((nr.nota_ultimo.isna() == nr.qt_convocados.isna()).all() and (nr.qt_convocados.dropna() <= nr.qt_reserva[nr.qt_convocados.notna()]).all()), True)
ok("bônus: cortes e últimos com asterisco", [int(nr[q].sum()) for q in ("corte_bonus", "ultimo_bonus")] + [int(nr[nr[q].isna()][s].sum()) for q, s in (("nota_corte", "corte_bonus"), ("nota_ultimo", "ultimo_bonus"))], [111, 50, 0, 0])
sc, sd = pd.read_csv(P/"dados/classificacao_sociedades.csv"), pd.read_csv(P/"dados/sociedades.csv")
ok("sociedades: registros, com nota, lista de sociedades", (len(sc), int((sc.tipo == "Com nota ou nível").sum()), len(sd)), (2421, 420, 72))
ok("sociedades: CBR em radiologia igual ao PDF oficial", sc[(sc.sociedade == "CBR") & (sc.especialidade == "Radiologia e Diagnóstico por Imagem") & (sc.tipo == "Com nota ou nível")].classificacao.value_counts().sort_index().tolist(), [47, 48, 45, 40])
ok("sociedades: quartis da SBA iguais ao PDF oficial", sc[(sc.sociedade == "SBA") & (sc.tipo == "Com nota ou nível")].classificacao.value_counts().sort_index().tolist(), [30, 29, 29, 30])
ok("sociedades: toda lista tem explicação e nada da SBR", (set(sc.sociedade) <= set(sd.sociedade), "SBR" in set(sc.sociedade), sc.isna().sum().sum()), (True, False, 0))
ok("sociedades: programas ligados, sempre na especialidade certa", {a: sorted(set(g.especialidade)) + [len(g)] for a, g in nr[nr.classificacao_sociedade.notna()].groupby(nr.classificacao_sociedade.str.split(":").str[0])},
   {"ABORL 2023": ["Otorrinolaringologia", 19], "CBR": ["Radiologia e Diagnóstico por Imagem", 35], "SBA": ["Anestesiologia", 28], "SBCT": ["Cirurgia Torácica", 5]})
ok("sociedades: mesmos dados nos dois painéis", all(pd.read_csv(P/f"dados/{q}.csv").equals(pd.read_parquet(f"painel/dados/{q}.parquet").astype(pd.read_csv(P/f"dados/{q}.csv").dtypes)) for q in ("classificacao_sociedades", "sociedades")), True)
pl = pd.read_excel("docs/pesquisa/nota_ultimo_convocado_2025_2026.xlsx", sheet_name="Por instituição"); pl = pl[~pl["Local de prática"].str.startswith("Lista de Espera Nacional")]
par = lambda d, *c: sorted(zip(*(d[x] for x in c)))
a_, b_ = par(pl, "Especialidade", "Tipo", "Instituição", "Convocados da reserva", "Nota do último convocado"), par(nr[nr.nota_ultimo.notna()], "especialidade", "tipo", "instituicao", "qt_convocados", "nota_ultimo")
ok("Enare: último convocado igual à planilha, menos um programa sem vaga na tabela oficial", ([x_ for x_ in a_ if x_ not in b_], [x_ for x_ in b_ if x_ not in a_], len(a_) - len(b_)), ([("Neurocirurgia", "Acesso direto", "Universidade Federal do Paraná - Complexo Hospital de Clínicas", 4, 900)], [], 1))
of = pd.concat([pd.read_csv(f"dados/brutos/residencia/enare_2025_vagas_{q}.csv", sep=";", encoding="utf-8-sig") for q in ("medica-ad", "medica")])
ok("Enare: vagas iguais à tabela oficial", (int(nr.qt_vagas.sum()), int(nr.qt_vagas_ampla.sum())), (int(of["Vagas Ofertadas Total"].sum()), int(of["Vagas Ampla Concorrência"].sum())))
ok("Enare: mesmos dados nos dois painéis", nr.equals(pd.read_parquet("painel/dados/notas_residencia.parquet").astype({"qt_convocados": float}).astype(nr.dtypes)), True)
hosp, vg = pd.read_csv(P/"dados/hospitais_enare.csv"), pd.read_csv(P/"dados/vagas_enare_2026.csv")
bruto = [q for q in json.load(open("dados/brutos/residencia/enare_2026_vagas.json", encoding="utf-8")) if q["tipoResidencia"] == "medica"]
ok("Enare 2026/2027: programas e vagas iguais ao mapa oficial", (len(vg), int(vg.qt_vagas.sum())), (len(bruto), sum(q["vagasOfertadas"] for q in bruto)))
ok("Enare 2026/2027: vagas por estado iguais ao mapa oficial", vg.assign(sg_uf=vg.sg_uf.where(vg.municipio != "Araporã", "GO")).groupby("sg_uf").qt_vagas.sum().to_dict(), pd.DataFrame(bruto).groupby("uf").vagasOfertadas.sum().to_dict())
import sqlite3, tempfile, zipfile
with tempfile.TemporaryDirectory() as t, zipfile.ZipFile("dados/brutos/ibge/Localidades_Brasil_2022_gpkg.zip") as zp:
    cx = sqlite3.connect(zp.extract(next(n for n in zp.namelist() if n.endswith(".gpkg")), t))
    ibge = {f"{a}/{b}" for a, b in cx.execute("select NM_MUN, SIGLA_UF from BR_localidades_2022")}; cx.close()
ok("Enare: toda cidade existe no IBGE, no estado certo", sorted({*nr.municipio_uf, *vg.municipio_uf} - ibge), [])
ok("Enare 2026/2027: cidade da prática, e não a da sede", [vg[vg.cenario.str.contains(a)].municipio_uf.unique().tolist() for a in ("Currais Novos", "Santa Casa de Uruguaiana", "Macrorregional de Caxias")], [["Currais Novos/RN"], ["Uruguaiana/RS"], ["Caxias/MA"]])
ok("Enare: São João Batista de Macaé separado do de Volta Redonda", vg[vg.hospital == "Hospital São João Batista"].groupby("municipio").qt_vagas.sum().to_dict(), {"Macaé": 10, "Volta Redonda": 14})
ok("Enare 2025/2026: a reserva militar não está no total de vagas", int(of["Vagas Ofertadas Total"].sum()), int(of[["Vagas Ampla Concorrência", "Vagas PNP", "Vagas PCD", "Vagas Indígena", "Vagas Quilombola"]].sum().sum()))
ok("hospitais: chave única, também sem diferenciar maiúsculas", int(hosp.hospital_local.str.lower().str.strip().duplicated().sum()), 0)
ok("hospitais: todo programa tem hospital e todo hospital tem programa", set(nr.hospital_local) | set(vg.hospital_local) == set(hosp.hospital_local), True); ok("hospitais", len(hosp), 394)
ok("hospitais: programas do Roberto Santos", int((nr.hospital_local == "Hospital Geral Roberto Santos, Salvador/BA").sum()), 23)
ok("hospitais: grafia única das especialidades", len({e.lower() for e in [*nr.especialidade, *vg.especialidade]}), len({*nr.especialidade, *vg.especialidade}))
ok("nada do Sisu nas páginas e medidas", [f for f in ("powerbi/medidas.dax", "scripts/paginas_powerbi.py", "scripts/gerar_pbip.py", "painel/app.py", "painel/consultas.py", "painel/assistente.py") if "sisu" in pathlib.Path(f).read_text(encoding="utf-8").lower()], [])
ok("residências sem dado de sexo ou raça", [q for q in z.columns if "sexo" in q or "rac" in q], [])
# Checagem de texto: parênteses, aspas e colunas citadas nas medidas
for f in [*P.glob("consultas/*.pq"), P/"medidas.dax"]:
    t = "\n".join(re.sub(r'^\s*//.*', "", l) for l in f.read_text(encoding="utf-8").splitlines()); s = re.sub(r'"[^"]*"', '""', t)
    ok(f"pares em {f.name}", all(s.count(i) == s.count(j) for i, j in ("()", "[]", "{}")) and t.count('"') % 2 == 0, True)
d = (P/"medidas.dax").read_text(encoding="utf-8")
col = {"fResultado": {"ano", "co_curso", "qt_inscritos", "qt_participantes", "qt_proficientes", "conceito", "situacao"}, "fArea": set(a.columns),
       "dArea": {"nr_area", "no_area", "pc_brasil"}, "dHospital": set(hosp.columns), "dEspecialidade": {"especialidade"}, "fVagasEnare": set(vg.columns), "fNotaResidencia": set(nr.columns), "fSociedade": set(sc.columns), "dSociedade": set(sd.columns), "fResidencia": {*z.columns, "municipio_uf"}, "dCurso": {"co_curso", "latitude", "curso", "curso_curto", "municipio_uf", "conceito_2026", "no_categoria"}}
ok("colunas citadas existem", [q for q in re.findall(r"\b(\w+)\[(\w+)\]", d) if q[1] not in col.get(q[0], set())], [])
defin = set(re.findall(r"'_Medidas'\[([^\]]+)\]", d)); usadas = set(re.findall(r"(?<![\w'])\[([^\]]+)\]", d)) - {"esperado", "obtido"}
ok("medidas citadas existem", sorted(usadas - defin), []); print(len(defin), "medidas")
raise SystemExit(f"{len(erros)} erro(s)" if erros else 0)
