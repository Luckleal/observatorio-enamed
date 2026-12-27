"""Nota do último convocado do cadastro reserva no Enare 2025/2026, por programa e instituição (residência médica).

Cruza, pela inscrição, a lista final da 3ª oportunidade com as convocações do site do Enare. As fontes trazem nomes:
tudo é lido em pasta temporária ou em memória e só sai o total por programa. Nada que identifique alguém é guardado.
A nota usa só a ampla concorrência (quem tem posição em lista de cota fica fora) e só chamadas até 31/03/2026, o prazo legal.
Chamada isolada, com mais de SALTO pessoas seguidas não chamadas logo à frente, não define a nota: a fila não chegou até ali.
Uso, na raiz: convocados_reserva.py [pasta com ad.pdf, pre.pdf e conv.json]"""
import collections, html, json, pathlib, re, sys, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import notas_residencia as nr

RAIZ = nr.RAIZ
SITE = "https://enare-ebserh-2025.conhecimento.fgv.br"
SALTO = 5
PRAZO = pd.Timestamp("2026-04-01")
K = ["k_inst", "k_cen", "k_tipo", "k_esp"]
NACIONAL = "Lista de Espera Nacional (veio de outra instituição)"


def abrir(url):
    for _ in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(SITE + url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("utf-8", "replace")
        except OSError as e:
            erro = e
    raise erro


def convocacoes():
    """(uf, cidade da sede, instituição, inscrição, data, hora) de cada convocação publicada."""
    inst = []
    for tr in re.findall(r"(?s)<tr.*?</tr>", abrir("/publico/instituicoesMedica")):
        if m := re.search(r"/Publico/InstituicaoPublicacao[^\"' ]*", tr):
            inst.append(([html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"(?s)<td.*?</td>", tr)][:3], html.unescape(m[0])))
    def ler(i):
        t = html.unescape(abrir(i[1]))
        achados = re.findall(r"(?s)Convocacao_[^<]*?_(\d{12})\.pdf.*?(\d\d/\d\d/\d{4}) às ([\d:]{8})", t)
        assert len(achados) == len(re.findall(r"DownloadArquivo2\?Id=", t)), "convocação fora do formato esperado"
        return [(*i[0], *a) for a in achados]
    with ThreadPoolExecutor(4) as e:
        return [c for parte in e.map(ler, inst) for c in parte]


def pessoas(arquivo):
    """Lista final com inscrição e posições. Fica só em memória."""
    import pymupdf
    from concurrent.futures import ProcessPoolExecutor
    with pymupdf.open(arquivo) as d:
        partes = [(arquivo, i, i + 100) for i in range(0, len(d), 100)]
    with ProcessPoolExecutor(6) as p:
        texto = [l for parte in p.map(nr.linhas, partes) for l in parte]
    saida, campo, inst, cen, prog = [], None, "", "", None
    for l in texto:
        if l.startswith("INSTITUIÇÃO :"):
            campo, inst, cen, prog = "i", l[13:].strip(), "", None
        elif l.startswith("CENÁRIO :"):
            campo, cen = "c", l[9:].strip()
        elif m := nr.TIPO.match(l):
            campo, prog = "p", (m[1], m[2].strip())
        elif l.startswith(("NOTA DA PROVA", "NOME", "Página", "OBJETIVA", "OPORTUNIDADE")):
            campo = None if prog else campo
        elif i := re.search(r"\b\d{12}\b", l):
            m, campo = nr.PESSOA.search(l), None
            pos = re.findall(r"\b\d+\b(?!ª)", l[m.end():])
            assert prog and inst and pos, "linha fora do formato esperado"
            final = float(m[1].replace(",", "."))
            saida.append((i[0], inst, cen, *prog, final, m[2], int(pos[0]), len(pos) > 1, nr.tem_bonus(l, final)))
        elif campo == "i": inst += " " + l
        elif campo == "c": cen += " " + l
        elif campo == "p": prog = (prog[0], prog[1] + " " + l)
    return pd.DataFrame(saida, columns=["ins", "inst", "cen", "tipo", "esp", "nota", "vaga", "pos", "cota", "bonus"])


COM_BONUS = '0.00"*"'


def montar(x, c):
    for a, b in zip(K, ["inst", "cen", "tipo", "esp"]):
        x[a] = x[b].map(nr.chave)
    # Programas iguais em tudo têm filas separadas na lista: a posição volta ao começo quando a fila muda
    x["fila"] = (x.groupby(K).pos.diff() < 0).groupby([x[a] for a in K]).cumsum()
    c["quando"] = pd.to_datetime(c.d + " " + c.h, dayfirst=True)
    c["k_c"] = c.inst_c.map(nr.chave)
    r = x[x.vaga == "Reserva"]
    m = c.merge(r, on="ins")
    propria, fora = m[m.k_c == m.k_inst], m[m.k_c != m.k_inst]
    r = r.merge(propria.sort_values("quando").drop_duplicates("ins")[["ins", "quando"]], on="ins", how="left")
    # Nota do último: só ampla, no prazo e sem salto na fila
    a = r[~r.cota & (r.quando.isna() | (r.quando < PRAZO))].sort_values(K + ["fila", "pos"]).copy()
    a["ch"] = a.ins.isin(m.ins)
    a["bloco"] = a.groupby(K + ["fila"]).ch.cumsum() - a.ch          # quem não foi chamado fica no bloco do próximo chamado
    a["salto"] = a.groupby(K + ["fila", "bloco"]).ch.transform("size") - 1
    primeiro_salto = a[a.ch & (a.salto > SALTO)].groupby(K + ["fila"]).pos.min().rename("lim")
    a = a.join(primeiro_salto, on=K + ["fila"])
    ok = a[a.quando.notna() & ~(a.pos >= a.lim)]
    isoladas = int((a.quando.notna() & (a.pos >= a.lim)).sum())
    d = r.groupby(K).agg(instituicao=("inst", "first"), cenario=("cen", "first"), tipo=("tipo", "first"), especialidade=("esp", "first"), na_reserva=("ins", "size"),
                         convocados=("quando", "count"), filas=("fila", "nunique"))
    d = d.join(ok.groupby(K).nota.min().rename("nota_ultimo")).join(ok[ok.bonus].groupby(K).nota.min().rename("com_bonus")).join(x[x.vaga == "Ampla"].groupby(K).nota.min().rename("corte_3a")).join(x[(x.vaga == "Ampla") & x.bonus].groupby(K).nota.min().rename("corte_com"))
    d = d[d.convocados > 0].reset_index()
    fora = fora.assign(n=fora.nota.where(~fora.cota & (fora.quando < PRAZO)))
    fora = fora.assign(com=fora.n.where(fora.bonus))
    f = fora.groupby(["k_c", "k_tipo", "k_esp"]).agg(instituicao=("inst_c", "first"), tipo=("tipo", "first"), especialidade=("esp", "first"), convocados=("ins", "nunique"), nota_ultimo=("n", "min"), com_bonus=("com", "min")).reset_index()
    f = f.rename(columns={"k_c": "k_inst"}).assign(cenario=NACIONAL, filas=1)
    d = pd.concat([d, f], ignore_index=True)
    sede = c.drop_duplicates("k_c").set_index("k_c")
    d["uf"], d["cidade_sede"] = d.k_inst.map(sede.uf), d.k_inst.map(sede.cid).replace(nr.SEM_CIDADE, "Lauro de Freitas")
    igual = d.cenario.map(nr.chave) == d.k_inst
    for col in ("instituicao", "especialidade", "cidade_sede"):
        d[col] = d[col].map(nr.arrumar)
    d["cenario"] = d.cenario.where(d.cenario == NACIONAL, d.cenario.map(nr.arrumar)).mask(igual, "Na própria instituição")
    d.loc[d.filas > 1, "cenario"] += " (reúne " + d.filas.astype(str) + " filas)"
    d["tipo"] = d.tipo.str.capitalize()
    return d, isoladas, m


def resumo_csv(e, reserva):
    """Vagas, reserva e convocados por especialidade, só com totais."""
    n = pd.read_parquet(RAIZ / "painel/dados/notas_residencia.parquet")
    q = n.groupby(["tipo", "especialidade"]).qt_vagas.sum().rename("vagas").to_frame().join(reserva, how="outer").join(e.set_index(["tipo", "especialidade"]).convocados.rename("chamados"), how="outer").fillna(0).astype(int)
    q["pct_chamados"] = (100 * q.chamados / q.cadastro_reserva.where(q.cadastro_reserva > 0)).round(1)
    q.reset_index().to_csv(RAIZ / "docs/pesquisa/convocados_cadastro_reserva_2025_2026.csv", index=False, sep=";", decimal=",", encoding="utf-8-sig")


def main():
    with tempfile.TemporaryDirectory() as t:
        pasta = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else t)
        partes = []
        for n, (url, sha) in nr.LISTAS.items():
            if not (pasta / f"{n}.pdf").exists():
                urllib.request.urlretrieve(nr.BASE + url, pasta / f"{n}.pdf")
            assert nr.hashlib.sha256((pasta / f"{n}.pdf").read_bytes()).hexdigest() == sha, f"{n}: a lista oficial mudou"
            partes.append(pessoas(str(pasta / f"{n}.pdf")))
        j = pasta / "conv.json"
        c = pd.DataFrame([l[:6] for l in (json.loads(j.read_text(encoding="utf-8")) if j.exists() else convocacoes())], columns=["uf", "cid", "inst_c", "ins", "d", "h"])
    x = pd.concat(partes, ignore_index=True)
    d, isoladas, m = montar(x, c)
    d["edicao"] = "2025/2026"
    ordem = ["especialidade", "tipo", "instituicao", "cenario", "cidade_sede", "uf", "na_reserva", "convocados", "corte_3a", "nota_ultimo", "ultimo_bonus"]
    d["ultimo_bonus"] = (d.nota_ultimo == d.com_bonus).map({True: "*", False: ""})
    d = d.sort_values(["especialidade", "tipo", "instituicao", "cenario"], ignore_index=True)
    d["corte_bonus"] = d.corte_3a.notna() & (d.corte_3a == d.corte_com)
    d = d[ordem + ["corte_bonus"]]
    assert d.nota_ultimo.dropna().between(500, 1000).all() and d.uf.notna().all() and not d.duplicated(ordem[:4] + ["cidade_sede"]).any()
    # Resumo: cada pessoa conta uma vez, e a nota é só da fila da própria instituição
    unicas = m.drop_duplicates("ins").groupby(["k_esp", "k_tipo"]).size()
    g = d[d.cenario != NACIONAL].groupby(["especialidade", "tipo"]).agg(programas=("nota_ultimo", "count"), menor=("nota_ultimo", "min"), mediana=("nota_ultimo", "median"), maior=("nota_ultimo", "max"))
    e = d[["especialidade", "tipo"]].drop_duplicates().join(g, on=["especialidade", "tipo"])
    com = set(d[(d.cenario != NACIONAL) & (d.ultimo_bonus == "*")][["especialidade", "tipo", "nota_ultimo"]].itertuples(index=False, name=None))
    e.insert(2, "convocados", [unicas[nr.chave(a), nr.chave(b)] for a, b in zip(e.especialidade, e.tipo)])
    e = e.fillna({"programas": 0}).astype({"programas": int})
    assert e.convocados.sum() == m.ins.nunique()
    total, linhas = d.convocados.sum(), len(d)
    # Linha sem nota e com um só convocado deixaria deduzir que a pessoa concorre por cota: fica fora da planilha
    d = d[d.nota_ultimo.notna()].reset_index(drop=True)
    r = x[x.vaga == "Reserva"]
    resumo_csv(e, r.groupby([r.tipo.str.capitalize().rename("tipo"), r.esp.map(nr.arrumar).rename("especialidade")]).size().rename("cadastro_reserva"))
    leia = ["Enare 2025/2026, residência médica. Fontes: lista final da 3ª oportunidade (FGV/Ebserh) e convocações publicadas no site do Enare por instituição.",
            "Nota do último convocado: menor nota final (0 a 1000, já com bônus) entre as pessoas da ampla concorrência chamadas do cadastro reserva até 31/03/2026.",
            "Asterisco (*) ao lado da nota: ela já inclui o bônus de 10%, dado a quem concluiu residência em Medicina de Família e Comunidade ou participou do Provab. A lista oficial não diz qual dos dois. Parte vem de decisão judicial. A coluna 'Bônus no último' repete a marca para permitir o filtro.",
            "Quem concorre também por cota conta em 'Convocados', mas não define a nota.",
            f"Chamadas isoladas, com mais de {SALTO} pessoas seguidas não chamadas à frente, ou depois do prazo contam em 'Convocados', mas não definem a nota. O site não diz o motivo de cada uma.",
            f"A aba 'Por instituição' só traz programas com nota ({len(d)} de {linhas} linhas com convocados). Programas sem nota pelas regras acima, ou que não chamaram ninguém da reserva, não aparecem.",
            "Aba 'Por especialidade': cada pessoa conta uma vez em 'Convocados'. As notas usam só a fila da própria instituição, sem a Lista de Espera Nacional.",
            "Lista de Espera Nacional: a pessoa estava na reserva de outra instituição. O site não informa o local de prática nesses casos.",
            "'Reúne filas': a lista oficial traz mais de um programa com o mesmo nome; a nota é a menor entre eles.",
            "A nota do último pode ser maior que o corte da 3ª oportunidade: quem foi aprovado na 1ª ou na 2ª já não disputava com quem entrou depois.",
            "Convocado não é matriculado. A nota de uma edição não prevê a da próxima.",
            "Há decisões judiciais na edição, publicadas pela FGV; elas podem ter mudado chamadas."]
    destino = RAIZ / "docs/pesquisa/nota_ultimo_convocado_2025_2026.xlsx"
    from openpyxl.styles import Alignment, Font, PatternFill
    with pd.ExcelWriter(destino, engine="openpyxl") as w:
        d[ordem].rename(columns=dict(zip(ordem, ["Especialidade", "Tipo", "Instituição", "Local de prática", "Cidade da sede", "UF", "Na reserva", "Convocados da reserva", "Corte na 3ª oportunidade", "Nota do último convocado", "Bônus no último"]))).to_excel(w, sheet_name="Por instituição", index=False)
        e.rename(columns=dict(zip(e.columns, ["Especialidade", "Tipo", "Convocados da reserva", "Programas com nota", "Menor nota do último", "Mediana", "Maior nota do último"]))).to_excel(w, sheet_name="Por especialidade", index=False)
        pd.DataFrame({"Como ler": leia}).to_excel(w, sheet_name="Como ler", index=False)
        for ws, larg in zip(w.book.worksheets, ([38, 17, 58, 50, 24, 6, 12, 14, 16, 16, 10], [42, 17, 14, 14, 16, 12, 16], [130])):
            for i, l in enumerate(larg):
                ws.column_dimensions[chr(65 + i)].width = l
            for cel in ws[1]:
                cel.font, cel.fill, cel.alignment = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F4E5F"), Alignment(wrap_text=True, vertical="center")
            ws.freeze_panes = "A2"
            if ws.max_column > 1:
                ws.auto_filter.ref = ws.dimensions
            for lin in ws.iter_rows(min_row=2):
                for cel in lin:
                    if ws[1][cel.column - 1].value.startswith(("Nota", "Corte", "Menor", "Mediana", "Maior")): cel.number_format = "0.00"
                    if ws.max_column == 1: cel.alignment = Alignment(wrap_text=True)
        # O asterisco fica no formato da célula: a nota continua sendo número
        a, b = w.sheets["Por instituição"], w.sheets["Por especialidade"]
        for i, l in enumerate(d.itertuples(index=False), 2):
            for cel, tem in ((a.cell(i, 9), l.corte_bonus), (a.cell(i, 10), l.ultimo_bonus == "*")):
                if tem: cel.number_format = COM_BONUS
        for i, l in enumerate(e.itertuples(index=False), 2):
            for cel, v in ((b.cell(i, 5), l.menor), (b.cell(i, 7), l.maior)):
                if (l.especialidade, l.tipo, v) in com: cel.number_format = COM_BONUS
    print(f"{m.ins.nunique()} pessoas da reserva convocadas; {len(d)} de {linhas} linhas; {d.instituicao.nunique()} instituições; {d.nota_ultimo.notna().sum()} com nota; {isoladas} chamadas isoladas fora da nota; soma {total}")
    return d, e


if __name__ == "__main__":
    main()
