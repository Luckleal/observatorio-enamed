"""Monta as páginas do relatório no projeto do Power BI (formato PBIR). REFAZ as páginas: mudanças feitas à mão nelas se perdem.
Uso, na raiz e com o Power BI fechado: paginas_powerbi.py PASTA_DO_MODELO [página que abre primeiro] [curso já escolhido]"""
import json, pathlib, shutil, sys
R = pathlib.Path(sys.argv[1])/"observatorio.Report"; PG = R/"definition/pages"
ABRE = sys.argv[2] if len(sys.argv) > 2 else "brasil"
INICIAL = sys.argv[3] if len(sys.argv) > 3 else None   # rótulo completo de dCurso[curso]; use só para testar
b = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
AZUL, ESCURO, CLARO, CINZA, TEXTO, APOIO = "#1B64BE", "#0F3D7D", "#84B9F3", "#7A8594", "#191919", "#4A5563"
PAGINAS = [("brasil", "Brasil"), ("faculdades", "Faculdades"), ("mapa", "Mapa"), ("curso", "Meu curso"), ("areas", "Áreas"), ("hospitais", "Hospitais Enare"), ("notas_residencia", "Notas residência"), ("sociedades", "Sociedades"), ("residencias", "Residências")]
# ---------- Peças do formato
def ler(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def grava(p, d): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
def lit(v): return {"expr": {"Literal": {"Value": v}}}
def txt(s): return lit("'" + s.replace("'", "''") + "'")
def cor(h): return {"solid": {"color": txt(h)}}
SIM, NAO = lit("true"), lit("false")
def pr(sel=None, **k): return {"properties": k, **({"selector": {"id": sel}} if sel else {})}
def campo(t, c, tipo, nome=None):
    return {"field": {tipo: {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, "queryRef": f"{t}.{c}", "nativeQueryRef": c, **({"displayName": nome} if nome else {})}
def med(c, nome=None): return campo("_Medidas", c, "Measure", nome)
def col(t, c, nome=None): return campo(t, c, "Column", nome)
def maximo(t, c, nome): return {"field": {"Aggregation": {"Expression": col(t, c)["field"], "Function": 4}}, "queryRef": f"Max({t}.{c})", "nativeQueryRef": f"Máximo de {c}", "displayName": nome}
def dax(c): return {"expr": med(c)["field"]}
def onde(t, c, *valores):
    return {"Version": 2, "From": [{"Name": "f", "Entity": t, "Type": 0}],
        "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": c}}], "Values": [[{"Literal": {"Value": v}}] for v in valores]}}}]}
def filtro(nome, t, c, *valores): return {"name": nome, "field": col(t, c)["field"], "type": "Categorical", "howCreated": "User", "filter": onde(t, c, *valores)}
def so2026(n): return filtro(f"ano_{n}", "fResultado", "ano", "2026L")
def cursos2026(n): return filtro(f"ed_{n}", "dCurso", "conceito_2026", *[f"'Conceito {i}'" for i in range(1, 6)], "'Sem conceito'")
def existe(n, medida): return {"name": f"tem_{n}", "field": med(medida)["field"], "type": "Advanced", "howCreated": "User", "filter": {"Version": 2, "From": [{"Name": "m", "Entity": "_Medidas", "Type": 0}],
    "Where": [{"Condition": {"Comparison": {"ComparisonKind": 1, "Left": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": medida}}, "Right": {"Literal": {"Value": "0L"}}}}}]}}
P, ordem = None, 0
def visual(nome, tipo, x, y, w, h, papeis=None, objetos=None, titulo=None, sub=None, alt=None, sort=None, extra=None, filtros=None, caixa=None):
    """titulo: texto fixo ou expressão de medida. caixa: ajustes do contêiner (fundo, borda, link)."""
    global ordem; ordem += 1
    v = {"visualType": tipo, "drillFilterOtherVisuals": True, **(extra or {})}
    if papeis: v["query"] = {"queryState": {k: {"projections": p if isinstance(p, list) else [p]} for k, p in papeis.items()}}
    if sort: v["query"]["sortDefinition"] = {"sort": [{"field": sort[0]["field"], "direction": sort[1]}]}
    if objetos: v["objects"] = objetos
    c = {"title": [pr(show=SIM, text=txt(titulo) if isinstance(titulo, str) else titulo, titleWrap=SIM)] if titulo else [pr(show=NAO)]}
    if sub: c["subTitle"] = [pr(show=SIM, text=txt(sub), fontSize=lit("10D"), fontColor=cor(APOIO), titleWrap=SIM)]
    if alt: c["general"] = [pr(altText=txt(alt))]
    c.update(caixa or {}); v["visualContainerObjects"] = c
    grava(P/f"visuals/{nome}/visual.json", {"$schema": b+"visualContainer/1.0.0/schema.json", "name": nome,
        "position": {"x": x, "y": y, "z": ordem*1000, "width": w, "height": h, "tabOrder": ordem*1000}, "visual": v, **({"filterConfig": {"filters": filtros}} if filtros else {})})
LISO = {"background": [pr(show=NAO)], "border": [pr(show=NAO)], "padding": [pr(top=lit("0D"), bottom=lit("0D"), left=lit("0D"), right=lit("0D"))]}
def texto(nome, x, y, w, h, *linhas):
    visual(nome, "textbox", x, y, w, h, objetos={"general": [pr(paragraphs=[{"textRuns": [{"value": t, "textStyle": {"fontFamily": "Segoe UI", "fontSize": f"{s}pt", "color": c, **({"fontWeight": "bold"} if n else {})}}]}
        for t, s, c, n in linhas])]}, caixa=LISO)
def pagina(nome, titulo, nota, filtros=None, interacoes=None):
    global P, ordem
    P, ordem = PG/nome, 0
    if (P/"visuals").exists(): shutil.rmtree(P/"visuals")
    grava(P/"page.json", {"$schema": b+"page/1.0.0/schema.json", "name": nome, "displayName": titulo, "displayOption": "FitToPage", "height": 720, "width": 1280,
        **({"filterConfig": {"filters": filtros}} if filtros else {}), **({"visualInteractions": [{"source": a, "target": c, "type": t} for a, c, t in interacoes]} if interacoes else {})})
    visual("topo", "shape", 0, 0, 1280, 56, objetos={"shape": [pr(tileShape=txt("rectangle"))], "fill": [pr(show=SIM), pr("default", fillColor=cor(ESCURO), transparency=lit("0D"))], "outline": [pr(show=NAO)]}, caixa=LISO)
    texto("marca", 24, 10, 224, 38, ("Observatório Enamed", 16, "#FFFFFF", True))
    visual("navegador", "pageNavigator", 248, 8, 1008, 40, objetos={
        "text": [pr("default", fontColor=cor("#DCE8F7"), fontSize=lit("9D")), pr("selected", fontColor=cor(ESCURO), bold=SIM, fontSize=lit("9D")), pr("hover", fontColor=cor("#FFFFFF"), fontSize=lit("9D"))],
        "fill": [pr("default", fillColor=cor(ESCURO), transparency=lit("0D")), pr("selected", fillColor=cor("#FFFFFF"), transparency=lit("0D")), pr("hover", fillColor=cor(AZUL), transparency=lit("0D"))],
        "outline": [pr("default", show=NAO), pr("selected", show=NAO), pr("hover", show=NAO)]}, alt="Navegação entre as páginas", caixa=LISO)
    texto("nota", 24, 664, 1232, 44, *[(l, 9, APOIO, False) for l in nota])
# ---------- Peças do relatório
def lista(nome, x, y, w, t, c, rotulo, h=64, modo="Dropdown", grupo=None, filtros=None, unico=False, inicial=None):
    visual(nome, "slicer", x, y, w, h, {"Values": col(t, c)}, {"data": [pr(mode=txt(modo))], "header": [pr(show=SIM, text=txt(rotulo), textSize=lit("10D"), fontColor=cor(APOIO))],
        "items": [pr(textSize=lit("10D"), fontColor=cor(TEXTO))], **({"general": [pr(selfFilterEnabled=SIM, filter={"filter": onde(t, c, inicial)})]} if inicial else {}), **({"selection": [pr(singleSelect=SIM)], "general": [pr(selfFilterEnabled=SIM, **({"filter": {"filter": onde(t, c, txt(INICIAL)["expr"]["Literal"]["Value"])}} if INICIAL else {}))]} if unico else {})},
        alt=rotulo, sort=(col(t, c), "Ascending"), filtros=filtros, extra={"syncGroup": {"groupName": grupo, "fieldChanges": True, "filterChanges": True}} if grupo else None,
        caixa={"padding": [pr(top=lit("2D"), bottom=lit("2D"), left=lit("8D"), right=lit("8D"))]} if modo == "Dropdown" else None)
def escolher(x, w): lista("escolha_curso", x, 72, w, "dCurso", "curso", "Escolha um curso (use a busca)", grupo="curso", filtros=[cursos2026("escolha")], unico=True)
def cartoes(nome, x, y, w, h, medidas, tam=24, rotulo=True, corv=AZUL, filtros=None, fundo=None):
    visual(nome, "cardVisual", x, y, w, h, {"Data": [med(*m) if isinstance(m, tuple) else med(m) for m in medidas]},
        {"value": [pr("default", fontSize=lit(f"{tam}D"), fontColor=cor(corv), labelDisplayUnits=lit("1D"), textWrap=SIM, horizontalAlignment=txt("left"))],
         "label": [pr("default", show=SIM if rotulo else NAO, fontSize=lit("10D"), fontColor=cor(APOIO))], "outline": [pr("default", show=NAO)],
         "layout": [pr(columnCount=lit(f"{len(medidas)}L"), maxTiles=lit(f"{len(medidas)}L"))]},
        alt="; ".join(m[-1] if isinstance(m, tuple) else m for m in medidas), filtros=filtros,
        caixa={"padding": [pr(top=lit("0D"), bottom=lit("0D"), left=lit("4D"), right=lit("4D"))], **({"background": [pr(show=SIM, color=cor(fundo), transparency=lit("0D"))]} if fundo else {})})
def tabela(nome, x, y, w, h, campos, titulo, sort, sub=None, filtros=None, larguras=None, folga=3, tam=10):
    visual(nome, "tableEx", x, y, w, h, {"Values": campos}, {"total": [pr(totals=NAO)], "columnHeaders": [pr(fontSize=lit(f"{tam}D"), bold=SIM, wordWrap=SIM)], "values": [pr(fontSize=lit(f"{tam}D"), wordWrap=SIM)],
        "grid": [pr(gridHorizontal=SIM, gridHorizontalColor=cor("#E9EEF4"), rowPadding=lit(f"{folga}D"))],
        **({"columnWidth": [{"properties": {"value": lit(f"{l}D")}, "selector": {"metadata": q["queryRef"]}} for q, l in zip(campos, larguras)]} if larguras else {})}, titulo, sub, titulo if isinstance(titulo, str) else "Resultado por área", sort, filtros=filtros)
def barras(nome, x, y, w, h, cat, valores, titulo, sort, inicio=None, fim=None, sub=None, cores=(AZUL, CINZA), erro=None, filtros=None, alt=None, rotulo="OutsideEnd", mostra_eixo=False):
    o = {"categoryAxis": [pr(showAxisTitle=NAO, axisType=txt("Categorical"), fontSize=lit("10D"), maxMarginFactor=lit("40L"))],
         "valueAxis": [pr(show=SIM if mostra_eixo else NAO, gridlineShow=SIM if mostra_eixo else NAO, gridlineColor=cor("#D5DCE5"), showAxisTitle=NAO, **({"start": lit(f"{inicio}D"), "end": lit(f"{fim}D")} if fim is not None else {}))],
         "labels": [pr(show=SIM if rotulo else NAO, fontSize=lit("10D"), color=cor(TEXTO), **({"labelPosition": txt(rotulo)} if rotulo else {}))], "legend": [pr(show=SIM if len(valores) > 1 else NAO, position=txt("Top"))],
         "dataPoint": [{"properties": {"fill": cor(c)}, "selector": {"metadata": v["queryRef"]}} for v, c in zip(valores, cores)]}
    if erro:
        lo, hi = erro
        serie = valores[0]["queryRef"]
        o["error"] = [{"properties": {"errorRange": {"kind": "ErrorRange", "explicit": {"isRelative": NAO, "lowerBound": dax(lo), "upperBound": dax(hi)}}},
                       "selector": {"data": [{"dataViewWildcard": {"matchingOption": 0}}], "metadata": serie, "highlightMatching": 1}},
                      {"properties": {"enabled": SIM, "barMatchSeriesColor": NAO, "barColor": cor(ESCURO), "barWidth": lit("2L"), "barBorderSize": lit("0L"), "markerShow": NAO}, "selector": {"metadata": serie}}]
    visual(nome, "clusteredBarChart", x, y, w, h, {"Category": cat, "Y": valores}, o, titulo, sub, alt or (titulo if isinstance(titulo, str) else nome), sort, filtros=filtros)
def botao(nome, x, y, w, rotulo, **link):
    visual(nome, "actionButton", x, y, w, 44, objetos={"icon": [pr(show=NAO)], "text": [pr(show=SIM), pr("default", text=txt(rotulo), fontColor=cor("#FFFFFF"), fontSize=lit("11D"), bold=SIM)],
        "fill": [pr(show=SIM), pr("default", fillColor=cor(AZUL), transparency=lit("0D")), pr("hover", fillColor=cor(ESCURO), transparency=lit("0D"))], "outline": [pr(show=NAO)]},
        alt=rotulo, caixa={**LISO, "visualLink": [pr(show=SIM, **{k: txt(v) for k, v in link.items()})]})
AREA = [col("dArea", "no_area", "Área"), med("Acertos do curso na área", "Curso"), med("Acertos do Brasil na área", "Brasil"), med("Leitura da área", "Leitura")]

# ---------- Brasil
pagina("brasil", "Brasil", ["Fonte: Inep, Conceito Enamed 2026. A diferença entre categorias não prova efeito da categoria: o perfil dos alunos também muda. Pública Municipal tem só 2 cursos.",
    "Projeto independente, sem vínculo com o Inep."], [so2026("brasil"), cursos2026("brasil")],
    [(v, f, "NoFilter") for v in ("conceitos", "categorias") for f in ("filtro_uf", "filtro_categoria")])
texto("titulo", 24, 72, 800, 64, ("Como foram os cursos no Enamed 2026?", 18, TEXTO, True), ("Proficiente é quem atingiu o padrão mínimo definido pelo Inep.", 10, APOIO, False))
lista("filtro_uf", 840, 72, 200, "dCurso", "sg_uf", "Estado"); lista("filtro_categoria", 1056, 72, 200, "dCurso", "no_categoria", "Categoria")
cartoes("cartoes", 24, 152, 1232, 96, ["Participantes", "% proficientes", "Cursos com conceito", "Cursos sem conceito"])
barras("conceitos", 24, 264, 608, 388, col("dCurso", "conceito_2026", "Conceito"), [med("Cursos no município", "Cursos")], dax("Título dos conceitos"), (col("dCurso", "conceito_2026"), "Ascending"),
    sub="Número de cursos em cada conceito. O 5 é o maior.", alt="Barras com o número de cursos por conceito, de 1 a 5, e sem conceito")
barras("categorias", 648, 264, 608, 388, col("dCurso", "no_categoria", "Categoria"), [med("Mediana dos cursos", "Mediana")], "Mediana do % de proficientes por categoria", (col("dCurso", "no_categoria"), "Ascending"), 0, 1.1,
    sub="Metade dos cursos da categoria fica acima deste valor.")

# ---------- Faculdades
fs = ["filtro_uf", "filtro_categoria", "filtro_conceito", "filtro_cidade"]; painel = ["nome", "cartoes", "leitura", "areas"]
pagina("faculdades", "Faculdades", ["Lista em ordem alfabética, de propósito: não é ranking. As áreas são estimativa do projeto; conceito e % proficientes são oficiais.",
    "Fonte: Inep, Conceito Enamed 2026. Projeto independente, sem vínculo com o Inep."], [so2026("fac")], [(f, p, "NoFilter") for f in fs for p in painel] + [("lista", f, "NoFilter") for f in fs] + [("areas", f, "NoFilter") for f in fs + ["lista"]])
lista("filtro_uf", 24, 72, 144, "dCurso", "sg_uf", "Estado"); lista("filtro_categoria", 184, 72, 208, "dCurso", "no_categoria", "Categoria")
lista("filtro_conceito", 408, 72, 168, "dCurso", "conceito_2026", "Conceito", filtros=[cursos2026("fc")]); lista("filtro_cidade", 592, 72, 208, "dCurso", "municipio_uf", "Cidade")
botao("limpar", 816, 82, 200, "Limpar tudo", type="ClearAllSlicers"); botao("ir", 1032, 82, 224, "Abrir em Meu curso", type="PageNavigation", navigationSection="curso")
lista("lista", 24, 152, 616, "dCurso", "curso", "Faculdades: clique em uma para ver as notas", 500, "Basic", "curso", [cursos2026("lista")], True)
cartoes("nome", 656, 152, 600, 56, ["Nome do curso"], 12, False, TEXTO)
NOTAS = [("Conceito do curso", "Conceito"), ("% proficientes do curso", "% proficientes"), ("% proficientes Brasil", "Brasil"), "Faixa provável"]
cartoes("cartoes", 656, 224, 600, 88, NOTAS, 12); cartoes("leitura", 656, 328, 600, 64, ["Leitura do curso", ("Tamanho da turma", "Turma")], 10, True, TEXTO)
tabela("areas", 656, 408, 600, 244, AREA, "Acertos por área (estimativa do projeto)", (col("dArea", "no_area"), "Ascending"), larguras=[275, 75, 75, 135], folga=1)

# ---------- Mapa
OESTE, LESTE, SUL, NORTE = -80, -28, -35, 7          # iguais aos de fundo_mapa.py
pagina("mapa", "Mapa", ["Só cursos com concluintes no Enamed 2026; outros 36 têm apenas alunos do 4º ano. O ponto é a sede do município, não o endereço. Círculo maior: mais cursos, nunca nota maior.",
    "Fontes: Inep, Conceito Enamed 2026; IBGE, Localidades do Brasil 2022 e malha dos estados. Projeto independente, sem vínculo com o Inep ou o IBGE."], [so2026("mapa"), cursos2026("mapa")],
    [("mapa", p, "DataFilter") for p in ("cursos", "areas")] + [("cursos", "areas", "DataFilter"), ("cursos", "mapa", "NoFilter"), ("areas", "mapa", "NoFilter"), ("areas", "cursos", "NoFilter")]
    + [(v, f, "NoFilter") for v in ("mapa", "cursos", "areas") for f in ("filtro_uf", "filtro_categoria", "filtro_conceito", "filtro_cidade")])
lista("filtro_uf", 24, 72, 144, "dCurso", "sg_uf", "Estado"); lista("filtro_categoria", 184, 72, 208, "dCurso", "no_categoria", "Categoria")
lista("filtro_conceito", 408, 72, 152, "dCurso", "conceito_2026", "Conceito")
lista("filtro_cidade", 576, 72, 680, "dCurso", "municipio_uf", "Cidade (escolha aqui ou clique no mapa)")
imagem = {"image": {"name": txt("mapa.png"), "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": "mapa.png"}}}, "scaling": txt("Fit")}}
escala = lambda a, z: [pr(show=NAO, showAxisTitle=NAO, gridlineShow=NAO, start=lit(f"{a}D"), end=lit(f"{z}D"))]
visual("mapa", "scatterChart", 24, 152, 536, 500, {"Category": col("dCurso", "municipio_uf", "Cidade"), "X": maximo("dCurso", "longitude", "Longitude"), "Y": maximo("dCurso", "latitude", "Latitude"), "Size": med("Cursos no município", "Cursos")},
    {"categoryAxis": escala(OESTE, LESTE), "valueAxis": escala(SUL, NORTE), "plotArea": [pr(image=imagem, transparency=lit("0D"))], "legend": [pr(show=NAO)], "bubbles": [pr(bubbleSize=lit("-20L"))],
     "dataPoint": [pr(defaultColor=cor(AZUL), fillTransparency=lit("20D"))], "categoryLabels": [pr(show=NAO)]},
    "Onde estão os cursos", "Clique em uma cidade para ver as notas. Outro clique solta.", "Mapa do Brasil com 231 municípios que têm curso com concluintes no Enamed 2026. A tabela ao lado traz todas as faculdades.")
tabela("cursos", 576, 152, 680, 224, [col("dCurso", "curso", "Faculdade"), med("Conceito do curso", "Conceito"), med("% proficientes"), med("Leitura do curso", "Leitura")], dax("Nome no mapa"), (col("dCurso", "curso"), "Ascending"), "Notas oficiais de 2026.", larguras=[300, 75, 115, 155])
visual("areas", "pivotTable", 576, 392, 680, 260, {"Rows": col("dCurso", "curso_curto", "Faculdade"), "Columns": col("dArea", "no_area", "Área"), "Values": med("Acertos por área no mapa", "Acertos")},
    {"columnHeaders": [pr(fontSize=lit("8D"), bold=SIM, wordWrap=SIM, autoSizeColumnWidth=NAO)], "rowHeaders": [pr(fontSize=lit("9D"), wordWrap=SIM)], "values": [pr(fontSize=lit("9D"))],
     "subTotals": [pr(columnSubtotals=NAO, rowSubtotals=SIM, rowSubtotalsPosition=txt("Top"), rowSubtotalsLabel=txt("Brasil"))],
     "columnWidth": [{"properties": {"value": lit("124D")}, "selector": {"metadata": "dCurso.curso_curto"}}, {"properties": {"value": lit("74D")}, "selector": {"metadata": "_Medidas.Acertos por área no mapa"}}]},
    dax("Título das áreas no mapa"), "Estimativa do projeto, 2026. ▲ acima ou ▼ abaixo do Brasil com diferença clara; * turma com menos de 30. Sem dados suficientes, não aparece.", "Acertos em cada área por faculdade da cidade escolhida")

# ---------- Meu curso
pagina("curso", "Meu curso", ["Faixa provável: quanto o percentual poderia variar com uma turma parecida. O grupo avaliado mudou entre as edições: a diferença entre os anos não prova melhora nem piora.",
    "Brasil em 2025: 67,6% pela planilha atual; o Inep divulgou 66,9%. A lista não traz 11 cursos que só aparecem em 2025. Fonte: Inep, Conceito Enade Medicina 2025 e Conceito Enamed 2026."])
escolher(24, 1232)
cartoes("cartoes", 24, 152, 1232, 96, [("Conceito do curso", "Conceito 2026"), ("% proficientes do curso", "% proficientes"), ("% proficientes Brasil", "Brasil"), ("Diferença para o Brasil (pontos)", "Diferença (pontos)"), ("Participantes do curso", "Participantes")], filtros=[so2026("c1")])
barras("faixa", 24, 264, 800, 228, col("fResultado", "ano", "Ano"), [med("% proficientes do curso", "Curso"), med("% proficientes Brasil", "Brasil")], "% de proficientes em 2025 e 2026, com a faixa provável do curso", (col("fResultado", "ano"), "Ascending"), 0, 1.1, cores=(CLARO, CINZA), erro=("Faixa mínima", "Faixa máxima"), rotulo=None, mostra_eixo=True)
cartoes("leitura", 840, 264, 416, 112, ["Leitura do curso"], 14, True, TEXTO, [so2026("c2")]); cartoes("explica", 840, 392, 416, 100, [("Explicação do curso", "Como ler")], 10, True, TEXTO, [so2026("c3")])
tabela("detalhe", 24, 508, 1232, 144, [col("fResultado", "ano", "Ano"), med("Inscritos do curso", "Inscritos"), med("Participantes do curso", "Participantes"), med("Proficientes do curso", "Proficientes"), med("Resultado do ano", "% proficientes"), med("Faixa provável"), col("fResultado", "conceito", "Conceito")], "Resultado oficial de cada ano", (col("fResultado", "ano"), "Descending"))

# ---------- Áreas
pagina("areas", "Áreas", ["O arquivo do Inep mistura concluintes e alunos do 4º ano. O projeto separa os grupos pela data prevista de formatura. \"Brasil\" é a média dos 281 cursos com estimativa mais confiável.",
    "\"Abaixo\" e \"acima\" só aparecem quando a diferença é clara e de pelo menos 5 pontos. Só 2026. Projeto independente, sem vínculo com o Inep."])
escolher(24, 1232)
cartoes("aviso", 24, 152, 1232, 48, ["Aviso das áreas"], 11, False, "#7A3412", fundo="#FFF4EC")
barras("areas", 24, 216, 640, 436, col("dArea", "no_area", "Área"), [med("Diferença na área (pontos)", "Diferença")], dax("Título das áreas"), (col("dArea", "no_area"), "Ascending"), -25, 25,
    sub="Diferença para o Brasil em pontos percentuais. Zero é a média do Brasil; a linha é a faixa provável.", erro=("Faixa mínima da área (pontos)", "Faixa máxima da área (pontos)"), alt="Diferença do curso para o Brasil em cada área, com faixa provável", rotulo=None, mostra_eixo=True)
tabela("detalhe", 680, 216, 576, 436, AREA[:3] + [med("Diferença na área (pontos)", "Diferença")] + AREA[3:], "Acertos por área", (col("dArea", "no_area"), "Ascending"))

# ---------- Hospitais do Enare
fh = ["filtro_uf", "filtro_cidade", "filtro_esp"]; direita = ["cartoes", "notas", "vagas"]
pagina("hospitais", "Hospitais Enare", ["Corte: menor nota da ampla após a 3ª oportunidade. Último convocado: menor nota da ampla na espera até 31/03/2026 (se foi um só, é a dele). Convocados: todos, também cotas e fora do prazo. * Nota com bônus de 10%.",
    "\"–\": sem chamado ou sem nota pelas regras. Lista Nacional fica fora. Nota não mede qualidade. Vagas: com cotas, sem reserva militar. Nome pode mudar entre edições; cidade de 2026/2027 pode ser a sede. Fonte: Ebserh e FGV."], None,
    [(a, z, "NoFilter") for a in ("notas", "vagas") for z in fh + ["lista", "cartoes", "notas", "vagas"] if a != z] + [("lista", f, "NoFilter") for f in fh])
lista("filtro_uf", 24, 72, 120, "dHospital", "sg_uf", "Estado"); lista("filtro_cidade", 160, 72, 260, "dHospital", "municipio_uf", "Cidade")
lista("filtro_esp", 436, 72, 604, "dEspecialidade", "especialidade", "Especialidade"); botao("limpar", 1056, 82, 200, "Limpar filtros", type="ClearAllSlicers")
tabela("lista", 24, 152, 396, 500, [col("dHospital", "hospital", "Hospital ou instituição"), col("dHospital", "municipio_uf", "Cidade")], "Clique em um hospital para ver as notas",
    (col("dHospital", "hospital"), "Ascending"), "Clique de novo para desmarcar.", [existe("lista", "Hospitais no Enare")], [235, 110], 1)
cartoes("cartoes", 436, 152, 820, 80, [("Hospitais no Enare", "Hospitais e instituições"), ("Programas com nota", "Com nota de corte"), ("Cortes do hospital", "Menor e maior corte"), ("Vagas em 2026/2027", "Vagas 2026/2027")], 14)
nr = lambda c, n: col("fNotaResidencia", c, n)
tabela("notas", 436, 248, 820, 236, [col("dEspecialidade", "especialidade", "Especialidade"), col("dHospital", "hospital_local", "Hospital"), nr("cenario", "Local de prática"), nr("tipo", "Tipo"), med("Nota da residência mostrada", "Corte"), med("Último convocado mostrado", "Último convocado"), med("Convocados da lista de espera", "Convocados"), med("Vagas no Enare", "Vagas")],
    "Nota de corte e nota do último convocado, seleção 2025/2026", (col("dEspecialidade", "especialidade"), "Ascending"), "Ordem alfabética, não é ranking. Classificação da sociedade: veja a página Notas residência.", larguras=[130, 155, 105, 75, 75, 80, 98, 52], folga=1)
tabela("vagas", 436, 500, 820, 152, [col("dEspecialidade", "especialidade", "Especialidade"), col("dHospital", "hospital_local", "Hospital"), col("fVagasEnare", "cenario", "Local de prática"), col("fVagasEnare", "tipo", "Tipo"), med("Vagas em 2026/2027", "Vagas")],
    "Vagas da seleção 2026/2027, ainda sem nota", (col("dEspecialidade", "especialidade"), "Ascending"), larguras=[170, 260, 175, 100, 60], folga=1)

# ---------- Notas da residência
fr = ["filtro_esp", "filtro_ies", "filtro_uf", "filtro_cidade", "filtro_tipo"]
pagina("notas_residencia", "Notas residência", ["Corte: menor nota da ampla após a 3ª oportunidade. Último convocado: menor nota da ampla na espera até 31/03/2026 (se foi um só, é a dele). \"–\": sem chamado ou sem nota pelas regras. Lista Nacional fica fora.",
    "Convocados: todos, também cotas e fora do prazo; não são matriculados. O último pode superar o corte: quem escolhe antes garante a vaga. Parte dos bônus é judicial. Fonte: Ebserh, FGV, CBR, SBA, SBCT e ABORL-CCF."], None,
    [("notas", f, "NoFilter") for f in fr])
lista("filtro_esp", 24, 72, 270, "fNotaResidencia", "especialidade", "Especialidade"); lista("filtro_ies", 310, 72, 350, "fNotaResidencia", "instituicao", "Instituição")
lista("filtro_uf", 676, 72, 100, "fNotaResidencia", "sg_uf", "Estado"); lista("filtro_cidade", 792, 72, 160, "fNotaResidencia", "municipio_uf", "Cidade")
lista("filtro_tipo", 968, 72, 142, "fNotaResidencia", "tipo", "Tipo"); botao("limpar", 1126, 82, 130, "Limpar", type="ClearAllSlicers")
cartoes("cartoes", 24, 152, 1232, 88, [("Programas no Enare", "Programas"), ("Instituições no Enare", "Instituições"), ("Vagas no Enare", "Vagas"), ("Aprovados na ampla", "Aprovados na ampla"), ("Lista de espera", "Na lista de espera"), ("Com nota do último convocado", "Com nota do último")])
tabela("notas", 24, 256, 1232, 396, [nr("especialidade", "Especialidade"), nr("instituicao", "Instituição"), nr("cenario", "Local de prática"), nr("municipio_uf", "Cidade"), nr("tipo", "Tipo"),
    med("Nota da residência mostrada", "Corte"), med("Último convocado mostrado", "Último"), med("Classificação da sociedade", "Sociedade"), med("Convocados da lista de espera", "Convocados"), med("Lista de espera", "Espera"), med("Vagas no Enare", "Vagas"), med("Aprovados na ampla", "Aprovados")], "Nota de corte e nota do último convocado, por programa", (col("fNotaResidencia", "especialidade"), "Ascending"),
    "Ordem alfabética, não é ranking. * Nota com bônus de 10% (MFC ou Provab; a lista não separa). Sociedade: escalas diferentes, não compare; na SBA, o 4º quartil é o mais alto; \"–\" não é nota ruim.",
    larguras=[150, 190, 140, 105, 75, 65, 65, 100, 90, 55, 50, 80], folga=2, tam=9)

# ---------- Sociedades médicas
fsoc = ["filtro_esp", "filtro_soc", "filtro_tipo", "filtro_uf"]
pagina("sociedades", "Sociedades", ["Achamos nota ou nível só em CBR, SBA, SBCT e ABORL-CCF (2023), cada uma com a sua escala: não compare. \"Credenciado\" não é nota. Quem não aparece não foi mal avaliado: pode não ter se inscrito.",
    "Um serviço pode aparecer mais de uma vez (especialidade, curso ou lista). Fonte: site de cada sociedade, consultado em 26/12/2026. Elaboração própria, sem vínculo com as sociedades."], None,
    [(v, f, "NoFilter") for v in ("servicos", "sociedades") for f in fsoc] + [("servicos", v, "NoFilter") for v in ("sociedades", "cartoes")] + [(f, "sociedades", "NoFilter") for f in fsoc if f != "filtro_soc"])
lista("filtro_esp", 24, 72, 300, "fSociedade", "especialidade", "Especialidade"); lista("filtro_soc", 340, 72, 250, "dSociedade", "sociedade", "Sociedade")
lista("filtro_tipo", 606, 72, 250, "fSociedade", "tipo", "O que publica"); lista("filtro_uf", 872, 72, 168, "fSociedade", "uf", "Estado"); botao("limpar", 1056, 82, 200, "Limpar filtros", type="ClearAllSlicers")
cartoes("cartoes", 24, 152, 1232, 80, [("Registros das sociedades", "Registros"), ("Registros com nota ou nível", "Com nota ou nível"), ("Sociedades na lista", "Sociedades com lista")], 20)
so = lambda c, n: col("fSociedade", c, n)
tabela("servicos", 24, 248, 1232, 220, [so("especialidade", "Especialidade"), so("servico", "Serviço"), so("classificacao", "Classificação"), so("sociedade", "Sociedade"), so("cidade", "Cidade"), so("uf", "Estado"), so("tipo", "O que é"), so("vigencia", "Data ou validade")],
    "Serviços nas listas das sociedades", (so("especialidade", "Especialidade"), "Ascending"), "Ordem alfabética, de propósito: não é ranking. Os nomes estão como na fonte.", larguras=[160, 310, 150, 110, 120, 75, 115, 135], folga=1)
ds = lambda c, n: col("dSociedade", c, n)
tabela("sociedades", 24, 484, 1232, 168, [ds("sociedade", "Sociedade"), ds("especialidades", "Especialidades"), ds("resultado", "O que achamos"), ds("como_ler", "Como ler"), ds("site", "Site")],
    "O que achamos em cada sociedade", (ds("sociedade", "Sociedade"), "Ascending"), larguras=[115, 190, 160, 460, 250], folga=1)

# ---------- Residências
pagina("residencias", "Residências", ["Não são todas as residências do país: a base traz só programas com bolsa do Ministério da Saúde. O painel do MEC de maio de 2026 conta 8.548 programas.",
    "Fonte: Ministério da Saúde, SIG-Residências 2026. Instituição é contada por CNPJ. Estar na mesma cidade de uma faculdade não prova vínculo com ela."], None,
    [("programas", f, "NoFilter") for f in ("filtro_uf", "filtro_cidade", "filtro_programa")])
texto("titulo", 24, 72, 400, 64, ("Residência médica com bolsa federal", 16, TEXTO, True), ("Base do Ministério da Saúde, 2026. Parte está sem bolsista.", 10, APOIO, False))
lista("filtro_uf", 440, 72, 120, "fResidencia", "sg_uf", "Estado"); lista("filtro_cidade", 576, 72, 208, "fResidencia", "municipio_uf", "Cidade")
lista("filtro_programa", 800, 72, 240, "fResidencia", "no_programa", "Especialidade"); botao("limpar", 1056, 82, 200, "Limpar filtros", type="ClearAllSlicers")
cartoes("cartoes", 24, 152, 1232, 96, [("Programas de residência", "Programas"), ("Programas com bolsista", "Com bolsista"), ("Instituições com residência", "Instituições"), ("Cidades com residência", "Cidades"), "Residentes com bolsa"])
tabela("programas", 24, 264, 1232, 388, [col("fResidencia", "no_instituicao", "Instituição"), col("fResidencia", "municipio_uf", "Cidade"), col("fResidencia", "no_programa", "Programa"), col("fResidencia", "tp_programa", "Tipo"),
    col("fResidencia", "qt_anos", "Anos"), med("Residentes com bolsa")], "Todos os programas da base", (col("fResidencia", "no_instituicao"), "Ascending"), "Ordem alfabética. Use os filtros para achar uma cidade ou especialidade.", larguras=[430, 190, 280, 130, 60, 100])

# ---------- Relatório
m = ler(PG/"pages.json"); m["pageOrder"], m["activePageName"] = [n for n, _ in PAGINAS], ABRE; grava(PG/"pages.json", m)
rec = R/"StaticResources/RegisteredResources"; rec.mkdir(parents=True, exist_ok=True)
for f in ("tema.json", "mapa.png"): shutil.copy(f"powerbi/{f}", rec/f)
rp = ler(R/"definition/report.json")
rp["themeCollection"]["customTheme"] = {"name": "tema.json", "reportVersionAtImport": {"visual": "2.0.0", "report": "3.0.0", "page": "2.0.0"}, "type": "RegisteredResources"}
outros = [x for x in rp.get("resourcePackages", []) if x["name"] != "RegisteredResources"]
rp["resourcePackages"] = outros + [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "tema.json", "path": "tema.json", "type": "CustomTheme"}, {"name": "mapa.png", "path": "mapa.png", "type": "Image"}]}]
grava(R/"definition/report.json", rp)
print({n: len(list((PG/n/"visuals").iterdir())) for n, _ in PAGINAS})
