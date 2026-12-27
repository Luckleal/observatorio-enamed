"""Gera um projeto do Power BI (PBIP) com as consultas e medidas de powerbi/. Uso: gerar_pbip.py DESTINO"""
import json, pathlib, re, sys
O = pathlib.Path("powerbi"); D = pathlib.Path(sys.argv[1]); N = "observatorio"
SM, RP = D/f"{N}.SemanticModel", D/f"{N}.Report"
def grava(p, t):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(t if isinstance(t, str) else json.dumps(t, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
def recua(t, n): return "\n".join("\t"*n + l if l.strip() else "" for l in t.strip().splitlines())
pq = {f.stem.split("_", 1)[1]: f.read_text(encoding="utf-8") for f in O.glob("consultas/*.pq")}
S, I, F = "string", "int64", "double"
tab = {
 "dCurso": dict(co_curso=I, no_ies=S, sg_ies=S, no_municipio=S, sg_uf=S, no_regiao=S, no_categoria=S, tp_rede=S, no_organizacao=S, curso_curto=S, curso=S, latitude=F, longitude=F, municipio_uf=S, conceito_2026=S),
 "dArea": dict(nr_area=I, no_area=S, pc_brasil=F),
 "fResultado": dict(ano=I, co_curso=I, qt_inscritos=I, qt_participantes=I, qt_proficientes=I, conceito=I, situacao=S),
 "fArea": dict(co_curso=I, nr_area=I, no_area=S, qt_provas=I, pc=F, pc_brasil=F, ic_inf=F, ic_sup=F, leitura=S, nivel_area=S),
 "fResidencia": dict(nu_cnpj=S, no_instituicao=S, no_municipio=S, sg_uf=S, tp_programa=S, no_programa=S, qt_anos=I, qt_residentes=I, municipio_uf=S),
 "dHospital": dict(hospital_local=S, hospital=S, municipio_uf=S, sg_uf=S, edicoes=S),
 "dEspecialidade": dict(especialidade=S),
 "fVagasEnare": dict(id=I, edicao=S, sg_uf=S, municipio=S, municipio_uf=S, hospital=S, hospital_local=S, instituicao=S, cenario=S, especialidade=S, tipo=S, qt_vagas=I),
 "fNotaResidencia": dict(edicao=S, sg_uf=S, municipio=S, instituicao=S, cenario=S, tipo=S, especialidade=S, qt_vagas=I, qt_vagas_ampla=I, qt_reserva=I, nota_corte=F, qt_ocupadas_ampla=I, situacao=S, municipio_uf=S, hospital=S, hospital_local=S, nota_ultimo=F, qt_convocados=I, corte_bonus=I, ultimo_bonus=I, classificacao_sociedade=S),
 "dSociedade": dict(sociedade=S, especialidades=S, resultado=S, como_ler=S, site=S, qt_servicos=I),
 "fSociedade": dict(sociedade=S, especialidade=S, servico=S, cidade=S, uf=S, classificacao=S, tipo=S, vigencia=S, url=S)}
chave = {("dCurso", "co_curso"), ("dArea", "nr_area"), ("dHospital", "hospital_local"), ("dEspecialidade", "especialidade"), ("dSociedade", "sociedade")}
for t, cols in tab.items():
    s = f"table {t}\n"
    for c, tipo in cols.items():
        s += f"\n\tcolumn {c}\n\t\tdataType: {tipo}\n" + ("\t\tisKey\n" if (t, c) in chave else "") + ("\t\tsortByColumn: nr_area\n" if (t, c) == ("dArea", "no_area") else "") + f"\t\tsummarizeBy: none\n\t\tsourceColumn: {c}\n"
    s += f"\n\tpartition {t} = m\n\t\tmode: import\n\t\tsource =\n{recua(pq[t], 4)}\n"
    grava(SM/f"definition/tables/{t}.tmdl", s)
dax = (O/"medidas.dax").read_text(encoding="utf-8").split("EVALUATE")[0]
dax = "\n".join(l for l in dax.splitlines() if not l.strip().startswith("//"))
med = re.findall(r"MEASURE '_Medidas'\[([^\]]+)\] =\n(.*?)(?=\n\s*MEASURE |\Z)", dax, re.S)
pct = {"% proficientes do curso", "% proficientes", "% proficientes Brasil", "Mediana dos cursos", "Faixa mínima", "Faixa máxima", "% acertos", "% acertos Brasil", "Acertos do curso na área", "Acertos do Brasil na área"}
s = "table _Medidas\n"
for nome, corpo in med:
    linhas = corpo.strip("\n").splitlines(); base = min(len(l) - len(l.lstrip()) for l in linhas if l.strip())
    fmt = "0.00" if nome in {"Nota da residência", "Nota do último convocado"} else "0.0%" if nome in pct else "0.0" if nome.endswith("(pontos)") else "#,0" if nome in {"Inscritos", "Participantes", "Participantes do curso", "Inscritos do curso", "Proficientes do curso", "Proficientes", "Cursos com conceito", "Cursos sem conceito", "Cursos no município", "Programas de residência", "Programas com bolsista", "Instituições com residência", "Cidades com residência", "Residentes com bolsa", "Hospitais no Enare", "Vagas em 2026/2027", "Programas com nota", "Programas no Enare", "Instituições no Enare", "Vagas no Enare", "Aprovados na ampla", "Lista de espera", "Com nota do último convocado", "Registros das sociedades", "Registros com nota ou nível", "Sociedades na lista"} else None
    s += f"\n\tmeasure '{nome}' =\n{recua(chr(10).join(l[base:] for l in linhas), 3)}\n" + (f"\t\tformatString: {fmt}\n" if fmt else "")
s += '\n\tcolumn vazio\n\t\tdataType: string\n\t\tisHidden\n\t\tsummarizeBy: none\n\t\tsourceColumn: vazio\n\n\tpartition _Medidas = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\t#table(type table [vazio = text], {})\n'
grava(SM/"definition/tables/_Medidas.tmdl", s)
e = 'expression PastaProjeto = ' + [l for l in pq["PastaProjeto"].splitlines() if not l.startswith("//")][0] + "\n"
for q in ("fnNomeProprio", "fnPlanilhaInep", "Planilha2026", "Planilha2025"):
    e += f"\nexpression {q} =\n{recua(pq[q], 2)}\n"
grava(SM/"definition/expressions.tmdl", e)
grava(SM/"definition/relationships.tmdl", "\n".join(
    f"relationship {n}\n\tfromColumn: {a}\n\ttoColumn: {b}\n" for n, a, b in (
    ("resultado_curso", "fResultado.co_curso", "dCurso.co_curso"), ("area_curso", "fArea.co_curso", "dCurso.co_curso"), ("area_area", "fArea.nr_area", "dArea.nr_area"),
    ("nota_hospital", "fNotaResidencia.hospital_local", "dHospital.hospital_local"), ("vaga_hospital", "fVagasEnare.hospital_local", "dHospital.hospital_local"),
    ("nota_especialidade", "fNotaResidencia.especialidade", "dEspecialidade.especialidade"), ("vaga_especialidade", "fVagasEnare.especialidade", "dEspecialidade.especialidade"), ("servico_sociedade", "fSociedade.sociedade", "dSociedade.sociedade"))))
grava(SM/"definition/database.tmdl", "database\n\tcompatibilityLevel: 1601\n")
grava(SM/"definition/model.tmdl", "model Model\n\tculture: pt-BR\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: pt-BR\n\nannotation __PBI_TimeIntelligenceEnabled = 0\n\n"
      + "\n".join(f"ref table {t}" for t in ["_Medidas", *tab]) + "\n")
b = "https://developer.microsoft.com/json-schemas/fabric/"
grava(SM/"definition.pbism", {"version": "4.2", "settings": {}})
grava(RP/"definition.pbir", {"$schema": b+"item/report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": f"../{N}.SemanticModel"}}})
r = b+"item/report/definition/"
grava(RP/"definition/version.json", {"$schema": r+"versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
grava(RP/"definition/report.json", {"$schema": r+"report/1.0.0/schema.json", "themeCollection": {}, "layoutOptimization": "None"})
grava(RP/"definition/pages/pages.json", {"$schema": r+"pagesMetadata/1.0.0/schema.json", "pageOrder": ["brasil"], "activePageName": "brasil"})
grava(RP/"definition/pages/brasil/page.json", {"$schema": r+"page/1.0.0/schema.json", "name": "brasil", "displayName": "Brasil", "displayOption": "FitToPage", "height": 720, "width": 1280})
grava(D/f"{N}.pbip", {"$schema": b+"pbip/pbipProperties/1.0.0/schema.json", "version": "1.0", "artifacts": [{"report": {"path": f"{N}.Report"}}], "settings": {"enableAutoRecovery": True}})
print(len(med), "medidas")
