"""Observatório Enamed: painel público. Lê só dados agregados por curso."""
import os
import pathlib
import unicodedata

import altair as alt
import pandas as pd
import streamlit as st

import consultas

PASTA = pathlib.Path(__file__).parent / "dados"
AZUL, CINZA, PRETO = "#257de0", "#b0b0b0", "#191919"
CONCEITOS = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0e3d7e"]
FONTE = "Fonte: Inep, Conceito Enade Medicina 2025, Conceito Enamed 2026 e microdados 2026 (arquivos obtidos em 24/12/2026). Elaboração própria, sem vínculo com o Inep."

st.set_page_config(page_title="Observatório Enamed", layout="wide")


def pct(v, casas=1):
    return f"{v:.{casas}f}%".replace(".", ",")


def mil(v):
    return f"{int(v):,}".replace(",", ".")


def pontos(v):
    return f"{v:+.1f}".replace(".", ",").replace("-", "−")


def sem_acento(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def nome_proprio(s):
    if not isinstance(s, str):
        return "Instituição sem nome na base"
    menores = {"de", "da", "do", "das", "dos", "e", "em", "a", "o", "para"}
    palavras = s.lower().split()
    return " ".join(p if i and p in menores else p.capitalize() for i, p in enumerate(palavras))


@st.cache_data
def carregar():
    c = pd.read_parquet(PASTA / "cursos.parquet")
    a = pd.read_parquet(PASTA / "areas.parquet")
    for col in ("pc_proficientes", "pc_ic_inferior", "pc_ic_superior"):
        c[col] = c[col].astype(float) * 100
    c25 = c[c.nu_ano == 2025].set_index("co_curso")
    c26 = c[c.nu_ano == 2026].copy()
    # A planilha de 2026 perdeu acentos em muitos nomes: quando só o acento muda, vale a grafia de 2025
    c26["nome"] = [nome_proprio(o if isinstance(o, str) and isinstance(n, str) and sem_acento(o).strip() == sem_acento(n).strip() else n)
                   for n, o in zip(c26.no_ies, c26.co_curso.map(c25.no_ies))]
    c26["sigla"] = [f" ({s})" if isinstance(s, str) and s != "-" and s != n else "" for s, n in zip(c26.sg_ies, c26.no_ies)]
    c26["local"] = c26.no_municipio + "/" + c26.sg_uf
    c26["rotulo"] = c26.nome + c26.sigla + ", " + c26.local
    repetido = c26.rotulo.duplicated(keep=False)
    c26.loc[repetido, "rotulo"] += ", código " + c26.co_curso.astype(str)
    c26 = c26.sort_values("rotulo", key=lambda s: s.map(sem_acento)).set_index("co_curso", drop=False)
    com = c26.pc_proficientes.notna()
    c26["Proficientes"] = ""
    c26.loc[com, "Proficientes"] = [
        f"{pct(p)} ({n} de {t})" for p, n, t in
        zip(c26.pc_proficientes[com], c26.qt_proficientes[com], c26.qt_participantes[com])]
    c26["Faixa provável"] = ""
    c26.loc[com, "Faixa provável"] = [
        f"{pct(i)} a {pct(s)}" for i, s in zip(c26.pc_ic_inferior[com], c26.pc_ic_superior[com])]
    return c26, c25, a


CURSOS, C2025, AREAS = carregar()
FONTE_ENARE = ("Fontes: Ebserh e FGV, resultado final do Enare 2025/2026 (05/02/2026), convocações da lista de espera por instituição, tabela de vagas de 2025/2026 (22/01/2026) e mapa de vagas de 2026/2027, "
               "obtidos em 25/12/2026; classificação: sites do CBR, SBA, SBCT e ABORL-CCF, 26/12/2026. Elaboração própria, sem vínculo com a Ebserh, a FGV, o Inep ou as sociedades.")
VALIDOS = CURSOS[CURSOS.pc_proficientes.notna()]
BRASIL = 100 * VALIDOS.qt_proficientes.sum() / VALIDOS.qt_participantes.sum()


def tabela(df, arquivo):
    t = pd.DataFrame({
        "Curso": df.rotulo, "Categoria": df.no_categoria,
        "Conceito": df.co_conceito.map(lambda v: "Sem conceito" if pd.isna(v) else str(int(v))),
        "Participantes": df.qt_participantes.map(lambda v: "Não disponível" if pd.isna(v) else str(int(v))),
        "Proficientes": df.Proficientes.replace("", "Não disponível"),
        "Faixa provável": df["Faixa provável"].replace("", "Não disponível")})
    st.dataframe(t, hide_index=True, width="stretch")
    st.download_button("Baixar CSV", t.to_csv(index=False, sep=";").encode("utf-8-sig"), arquivo, "text/csv")


def rodape(fonte=FONTE):
    st.divider()
    st.caption(fonte)


def nota(v):
    return "Sem nota" if pd.isna(v) else f"{v:.2f}".replace(".", ",")


def escolher_curso():
    """Curso atual: vem do link (?curso=) ou da última escolha."""
    opcoes = list(CURSOS.index)
    if "curso" not in st.session_state:
        pedido = st.query_params.get("curso", "")
        st.session_state.curso = int(pedido) if pedido.isdigit() and int(pedido) in CURSOS.index else None
    atual = st.session_state.curso
    novo = st.selectbox("Escolha um curso", opcoes, index=opcoes.index(atual) if atual in opcoes else None,
                        format_func=lambda k: CURSOS.rotulo[k], placeholder="Digite a instituição, a sigla ou a cidade")
    st.session_state.curso = novo
    if novo is None:
        st.query_params.clear()
        st.info("Escolha um curso para ver o resultado.")
        return None
    st.query_params["curso"] = str(novo)
    return CURSOS.loc[novo]


def limpar():
    st.session_state.update(f_uf="Todos", f_cat="Todas", f_tam="Todas")


# ---------------------------------------------------------------- Brasil
def pagina_brasil():
    st.title(f"Enamed 2026: {pct(BRASIL)} dos participantes foram proficientes")
    st.write(f"{mil(VALIDOS.qt_proficientes.sum())} de {mil(VALIDOS.qt_participantes.sum())} participantes, "
             f"em {len(VALIDOS)} cursos de medicina com conceito.")
    a, b, c = st.columns(3)
    uf = a.selectbox("Estado", ["Todos"] + sorted(CURSOS.sg_uf.unique()), key="f_uf")
    cat = b.selectbox("Categoria", ["Todas"] + sorted(CURSOS.no_categoria.unique()), key="f_cat")
    tam = c.selectbox("Tamanho da turma", ["Todas", "Menos de 30", "30 a 99", "100 ou mais"], key="f_tam")
    d = CURSOS
    if uf != "Todos":
        d = d[d.sg_uf == uf]
    if cat != "Todas":
        d = d[d.no_categoria == cat]
    if tam != "Todas":
        n = d.qt_participantes.astype(float).fillna(0)
        d = d[{"Menos de 30": n < 30, "30 a 99": (n >= 30) & (n < 100), "100 ou mais": n >= 100}[tam]]
    if len(d) < len(CURSOS):
        st.button("Limpar filtros", on_click=limpar)
    if d.empty:
        st.warning("Nenhum curso combina com esses filtros.")
        return rodape()
    v = d[d.pc_proficientes.notna()]
    if v.empty:
        st.info("Os cursos selecionados não receberam conceito em 2026.")
        tabela(d, "cursos.csv")
        return rodape()

    m = st.columns(4)
    m[0].metric("Proficientes na seleção", pct(100 * v.qt_proficientes.sum() / v.qt_participantes.sum()))
    m[1].metric("Cursos com conceito", len(v))
    m[2].metric("Com conceito 4 ou 5", int((v.co_conceito >= 4).sum()))
    m[3].metric("Sem conceito", len(d) - len(v))

    e, f = st.columns(2, gap="large")
    with e:
        st.subheader("Quantos cursos há em cada conceito")
        q = v.co_conceito.astype(int).value_counts().reindex(range(1, 6), fill_value=0)
        g = pd.DataFrame({"Conceito": [str(i) for i in q.index], "Cursos": q.values})
        base = alt.Chart(g).encode(
            x=alt.X("Conceito:O", axis=alt.Axis(labelAngle=0, title="Conceito (5 é o maior)", labelFontSize=14)),
            y=alt.Y("Cursos:Q", axis=None))
        barras = base.mark_bar(cornerRadiusEnd=4, size=48).encode(
            color=alt.Color("Conceito:O", scale=alt.Scale(domain=list("12345"), range=CONCEITOS), legend=None),
            tooltip=["Conceito", "Cursos"])
        st.altair_chart((barras + base.mark_text(dy=-9, fontSize=15, color=PRETO).encode(text="Cursos:Q"))
                        .properties(height=330), width="stretch")
        if len(d) > len(v):
            st.caption(f"Mais {len(d) - len(v)} sem conceito. Não receber conceito não significa resultado ruim.")
    with f:
        st.subheader("Os tipos de instituição se sobrepõem")
        g = v[["rotulo", "no_categoria", "pc_proficientes", "Proficientes", "Faixa provável"]].copy()
        g["y"] = (pd.Series(range(len(g)), index=g.index) * 0.618) % 1
        med = g.groupby("no_categoria").pc_proficientes.agg(["median", "size"]).reset_index()
        ordem = med.sort_values("median", ascending=False).no_categoria.tolist()
        linha = alt.Y("no_categoria:N", sort=ordem, title=None, axis=alt.Axis(labelLimit=190, labelFontSize=13))
        x = alt.X("pc_proficientes:Q", title="% de concluintes proficientes", scale=alt.Scale(domain=[0, 100]))
        pts = alt.Chart(g).mark_circle(size=42, opacity=.45, color=AZUL).encode(
            x=x, y=linha, yOffset=alt.YOffset("y:Q", scale=alt.Scale(domain=[-.3, 1.3])),
            tooltip=[alt.Tooltip("rotulo", title="Curso"), "Proficientes", "Faixa provável"])
        tr = alt.Chart(med[med["size"] >= 5]).mark_tick(color=PRETO, thickness=3, size=30).encode(x="median:Q", y=linha)
        st.altair_chart((pts + tr).properties(height=330), width="stretch")
        st.caption("Cada ponto é um curso; o traço é a mediana (só com 5 cursos ou mais). "
                   "A diferença não prova efeito da categoria: o perfil dos alunos também muda.")

    with st.expander("Por que o tamanho da turma importa"):
        g = v[["rotulo", "pc_proficientes", "Proficientes", "Faixa provável"]].copy()
        g["Participantes"] = v.qt_participantes.astype(int)
        pts = alt.Chart(g).mark_circle(size=45, opacity=.5, color=AZUL).encode(
            x=alt.X("Participantes:Q"), y=alt.Y("pc_proficientes:Q", title="% proficientes", scale=alt.Scale(domain=[0, 100])),
            tooltip=[alt.Tooltip("rotulo", title="Curso"), "Participantes", "Proficientes", "Faixa provável"])
        ref = alt.Chart(pd.DataFrame({"y": [BRASIL]})).mark_rule(color=PRETO, strokeDash=[5, 4]).encode(y="y:Q")
        st.altair_chart((pts + ref).properties(height=320), width="stretch")
        st.caption(f"Linha tracejada: Brasil, {pct(BRASIL)}. Em turmas pequenas, poucos alunos mudam muito o percentual, "
                   "por isso elas aparecem mais nos extremos.")
    with st.expander("Ver os dados em tabela"):
        st.caption("Ordem alfabética, de propósito: em quase todos os cursos a faixa provável alcança mais de um conceito.")
        tabela(d, "enamed_2026_cursos.csv")
    rodape()


# ---------------------------------------------------------------- Curso
def cabecalho(c):
    st.title(c.nome)
    st.write(f"{c['local']} · {c.no_categoria} · código {c.co_curso}")


def pagina_curso():
    c = escolher_curso()
    if c is None:
        return rodape()
    cabecalho(c)
    if pd.isna(c.pc_proficientes):
        st.info(f"Este curso não recebeu conceito em 2026. Havia {int(c.qt_inscritos)} concluinte(s) inscrito(s). "
                "Isso não significa resultado ruim.")
        return rodape()
    a, b = st.columns([1, 3])
    a.metric("Conceito oficial 2026", int(c.co_conceito))
    b.markdown(f"### {c.qt_proficientes} de {c.qt_participantes} concluintes foram proficientes ({pct(c.pc_proficientes)})")
    b.write(f"No Brasil, foram {pct(BRASIL)}.")
    if c.qt_participantes < 30:
        st.warning(f"Turma pequena: {c.qt_participantes} participantes. Poucos alunos mudam bastante o percentual.")

    if c.pc_ic_inferior > BRASIL:
        titulo = "O curso ficou acima do percentual do Brasil"
    elif c.pc_ic_superior < BRASIL:
        titulo = "O curso ficou abaixo do percentual do Brasil"
    else:
        titulo = "Os dados não mostram diferença clara em relação ao Brasil"
    st.subheader(titulo)
    faixas = pd.DataFrame({"i": [0, 40, 60, 75, 90], "f": [40, 60, 75, 90, 100],
                           "m": [20, 50, 67.5, 82.5, 95], "t": list("12345")})
    ex = alt.Scale(domain=[0, 100])
    eixo = alt.Axis(values=[0, 40, 60, 75, 90, 100], title="% proficientes", labelFontSize=13)
    fundo = alt.Chart(faixas).mark_rect(stroke="white", strokeWidth=2, color="#f0f0f0").encode(
        x=alt.X("i:Q", scale=ex, axis=eixo), x2="f:Q")
    num = alt.Chart(faixas).mark_text(fontSize=15, color="#555555", y=14).encode(x=alt.X("m:Q", scale=ex), text="t:N")
    um = pd.DataFrame({"p": [c.pc_proficientes], "i": [c.pc_ic_inferior], "s": [c.pc_ic_superior],
                       "Curso": [c.Proficientes], "Faixa provável": [c["Faixa provável"]]})
    barra = alt.Chart(um).mark_rule(strokeWidth=8, opacity=.35, color=AZUL, y=62).encode(x=alt.X("i:Q", scale=ex), x2="s:Q")
    ponto = alt.Chart(um).mark_circle(size=230, color=AZUL, stroke="white", strokeWidth=2, opacity=1, y=62).encode(
        x=alt.X("p:Q", scale=ex), tooltip=["Curso", "Faixa provável"])
    br = pd.DataFrame({"x": [BRASIL], "t": [f"Brasil {pct(BRASIL)}"]})
    traco = alt.Chart(br).mark_rule(color=PRETO, strokeWidth=2, y=34, y2=90).encode(x=alt.X("x:Q", scale=ex))
    texto = alt.Chart(br).mark_text(y=102, fontSize=13, color=PRETO).encode(x=alt.X("x:Q", scale=ex), text="t:N")
    st.altair_chart((fundo + num + barra + traco + ponto + texto).properties(height=175), width="stretch")
    st.caption("Os números de 1 a 5 no topo são os conceitos. Barra clara: faixa provável.")
    st.write(f"**Faixa provável: {c['Faixa provável']}.** É quanto o percentual poderia variar com uma turma parecida. "
             "O conceito oficial não muda por causa dela.")

    e, f = st.columns(2, gap="large")
    with e:
        st.subheader("Entre cursos comparáveis")
        grupos = {"Mesma categoria": VALIDOS[VALIDOS.no_categoria == c.no_categoria],
                  "Mesmo estado": VALIDOS[VALIDOS.sg_uf == c.sg_uf], "Brasil": VALIDOS}
        qual = st.radio("Comparar com", list(grupos), horizontal=True)
        g = grupos[qual]
        if len(g) < 5:
            st.caption("Esse grupo tem menos de 5 cursos. Mostramos o Brasil.")
            g = VALIDOS
        g = g[["co_curso", "rotulo", "pc_proficientes", "Proficientes"]].copy()
        g["y"] = (pd.Series(range(len(g)), index=g.index) * 0.618) % 1
        g["este"] = g.co_curso == c.co_curso
        base = alt.Chart(g).encode(
            x=alt.X("pc_proficientes:Q", title="% proficientes", scale=ex),
            y=alt.Y("y:Q", axis=None, scale=alt.Scale(domain=[-.2, 1.2])),
            tooltip=[alt.Tooltip("rotulo", title="Curso"), "Proficientes"])
        st.altair_chart((base.transform_filter("!datum.este").mark_circle(size=50, color=CINZA, opacity=.6)
                         + base.transform_filter("datum.este").mark_circle(size=230, color=AZUL, stroke="white", strokeWidth=2, opacity=1))
                        .properties(height=190), width="stretch")
        st.caption("Ponto azul: este curso. Cinza: os demais.")
    with f:
        st.subheader("2025 e 2026")
        if c.co_curso not in C2025.index:
            st.info("Não encontramos resultado de 2025 com o mesmo código de curso.")
        elif pd.isna(C2025.pc_proficientes[c.co_curso]):
            st.info("O Inep não tem resultado de 2025 publicado para este curso.")
        else:
            p = C2025.loc[c.co_curso]
            g = pd.DataFrame({"Ano": ["2025", "2026"], "p": [p.pc_proficientes, c.pc_proficientes],
                              "i": [p.pc_ic_inferior, c.pc_ic_inferior], "s": [p.pc_ic_superior, c.pc_ic_superior]})
            g["Percentual"] = g.p.map(pct)
            y = alt.Y("Ano:N", title=None, axis=alt.Axis(labelFontSize=14))
            h = alt.Chart(g).encode(y=y)
            st.altair_chart((h.mark_rule(strokeWidth=8, opacity=.35, color=AZUL).encode(
                                x=alt.X("i:Q", scale=ex, title="% proficientes e faixa provável"), x2="s:Q")
                             + h.mark_circle(size=200, color=AZUL, stroke="white", strokeWidth=2, opacity=1).encode(x=alt.X("p:Q", scale=ex), tooltip=["Ano", "Percentual"])
                             + h.mark_text(dy=-17, fontSize=13, color=PRETO).encode(x=alt.X("p:Q", scale=ex), text="Percentual"))
                            .properties(height=190), width="stretch")
            st.caption("Resultados oficiais do Inep. O grupo avaliado mudou de um ano para o outro: "
                       "use a diferença como pista, não como prova de melhora ou piora.")
    if st.button("Ver o desempenho por área", type="primary"):
        st.switch_page(P_AREAS)
    rodape()


# ---------------------------------------------------------------- Áreas
def pagina_areas():
    c = escolher_curso()
    if c is None:
        return rodape()
    cabecalho(c)
    if pd.isna(c.pc_proficientes):
        st.info("Este curso não recebeu conceito em 2026. Isso não significa resultado ruim.")
        return rodape()
    if c.nivel_area == "oculto":
        if c.qt_participantes < 20:
            st.info("Turma muito pequena para analisar por área.")
        else:
            st.info("Os dados públicos não permitem separar com segurança concluintes e alunos do 4º ano neste curso. "
                    "Por isso, não mostramos as áreas. O conceito oficial continua válido.")
        return rodape()
    g = AREAS[AREAS.co_curso == c.co_curso].copy()
    g["no_area"] = g.no_area.replace("Medicina da Família e Comunidade", "Medicina de Família")
    pequena = c.qt_participantes < 30
    if pequena:
        g["leitura"] = "turma pequena"
    baixas = g[g.leitura == "abaixo"].sort_values("dif")
    if pequena:
        titulo = "Turma pequena: use as áreas só como pista"
    elif len(baixas) == 0:
        titulo = "Nenhuma área fica claramente abaixo do Brasil"
    elif len(baixas) == 1:
        titulo = f"{baixas.no_area.iloc[0]} é a área para olhar primeiro"
    else:
        titulo = f"{len(baixas)} áreas ficam abaixo do Brasil; a maior distância é em {baixas.no_area.iloc[0]}"
    st.subheader(titulo)
    st.badge("Estimativa do projeto, não é dado oficial por área", color="orange")
    ordem = st.radio("Ordem", ["Diferença para o Brasil", "Ordem da prova"], horizontal=True)
    g = g.sort_values("dif" if ordem.startswith("Dif") else "nr_area")
    g["Acertos"], g["Brasil"] = g.pc.map(pct), g.pc_brasil.map(pct)
    g["Diferença"] = g.dif.map(lambda v: pontos(v) + " pontos")
    lo, hi = min(40, g.ic_inf.min() // 5 * 5), min(100, max(85, -(-g.ic_sup.max() // 5) * 5))
    ex = alt.Scale(domain=[lo, hi], zero=False)
    nome = alt.Y("no_area:N", sort=g.no_area.tolist(), title=None, axis=alt.Axis(labelLimit=170, labelFontSize=13))
    h = alt.Chart(g).encode(y=nome)
    dica = [alt.Tooltip("no_area", title="Área"), "Acertos", "Brasil", "Diferença", alt.Tooltip("leitura", title="Leitura")]
    st.altair_chart((h.mark_rule(strokeWidth=8, opacity=.35, color=AZUL).encode(x=alt.X("ic_inf:Q", scale=ex, title="% de acertos"), x2="ic_sup:Q")
                     + h.mark_tick(color=PRETO, thickness=3, size=26).encode(x=alt.X("pc_brasil:Q", scale=ex))
                     + h.mark_circle(size=190, color=AZUL, stroke="white", strokeWidth=2, opacity=1).encode(x=alt.X("pc:Q", scale=ex), tooltip=dica))
                    .properties(height=350), width="stretch")
    st.caption("Ponto: este curso. Barra clara: faixa provável. Traço preto: média dos 281 cursos com estimativa mais confiável.")
    st.dataframe(g[["no_area", "leitura", "Diferença", "Acertos", "Brasil"]].rename(
        columns={"no_area": "Área", "leitura": "Leitura"}), hide_index=True, width="stretch")
    conf = ("os totais deste curso conferem com os oficiais" if c.nivel_area == "alta" or pequena
            else "neste curso há uma pequena diferença para os totais oficiais")
    if pequena and c.nivel_area == "média":
        conf = "a confiança neste curso é média, pelo tamanho da turma ou por pequena diferença nos totais"
    st.markdown(f"""**Como ler.** O arquivo do Inep mistura concluintes e alunos do 4º ano. Separamos os grupos pela data
prevista de formatura; {conf}. São só 10 a 16 questões por área, então trate o resultado como sinal para investigar,
junto com as avaliações internas. "Abaixo" ou "acima" aparece apenas quando a diferença é de 5 pontos ou mais e passa
no teste estatístico; o resto é "perto".""")
    rodape()


# ---------------------------------------------------------------- Residência (Enare)
LEIA = """**Como ler.** A nota de corte é a menor nota de quem ocupou vaga da ampla concorrência depois da 3ª oportunidade de escolha.
Depois dela, os hospitais chamam a lista de espera (cadastro reserva) para as vagas que sobram. Quem escolhe na 1ª ou na 2ª oportunidade garante a vaga; por isso, às vezes alguém com nota maior fica na espera.
A escala vai de 0 a 1.000. "Vagas" inclui as cotas, mas não a reserva militar, que a fonte conta à parte; "aprovados" conta só a ampla concorrência. Com um só aprovado, a nota de corte é a dele.

**Bônus de 10%.** O edital dá 10% a mais na nota a quem concluiu residência em Medicina de Família e Comunidade (MFC) ou participou do Provab. A lista oficial não diz qual dos dois, por isso não dá para separar só MFC.
O asterisco (*) marca a nota que já inclui o bônus. Parte dos bônus vem de decisão judicial ainda provisória.

**Último convocado.** É a menor nota entre as pessoas da ampla concorrência chamadas da lista de espera até 31/03/2026. Mostra até onde a fila andou.
Convocado não é matriculado, e a nota de uma edição não prevê a da próxima. A nota do último pode ser maior que a de corte: quem foi aprovado na 1ª ou na 2ª oportunidade já tinha a vaga garantida.
"Convocados" conta todos os chamados da lista de espera do programa, também os de cota, os de depois do prazo e os chamados muito à frente da fila. Esses três não definem a nota. Com um só convocado, a nota é a dele.
O traço (–) quer dizer que ninguém foi chamado ou que não há nota por essas regras.
Decisões judiciais podem ter mudado algumas chamadas. As da Lista de Espera Nacional ficam fora, porque a fonte não diz o local de prática.

**Classificação da sociedade.** Achamos nota ou nível em só 4 sociedades: CBR (radiologia), SBA (anestesiologia), SBCT (cirurgia torácica) e ABORL-CCF (otorrinolaringologia, de 2023).
Cada uma mede de um jeito: não compare uma com a outra. Na SBA, o 4º quartil é o mais alto e o 1º, o mais baixo; "não elegível" quer dizer que o centro ainda não completou um ciclo de 3 anos, não que foi reprovado. O traço (–) quer dizer que a sociedade não classifica ou que não achamos o serviço com certeza; não é nota ruim. Veja a página "Sociedades médicas".

**O que falta.** Seleções próprias, como USP e SUS-SP, não estão aqui. As notas das cotas ficaram fora: os grupos são pequenos e o dado é sensível."""
ORDEM = "\\* Nota com bônus de 10% (MFC ou Provab). Ordem alfabética, de propósito: não é ranking. A nota não mede a qualidade do hospital nem do programa."


@st.cache_data
def carregar_residencia():
    return tuple(pd.read_parquet(PASTA / f"{n}.parquet") for n in ("notas_residencia", "vagas_enare_2026", "hospitais_enare"))


def filtrar(d, **valores):
    for coluna, valor in valores.items():
        if valor not in (None, "Todas", "Todos"):
            d = d[d[coluna] == valor]
    return d


def tabela_residencia(r, coluna, titulo, arquivo):
    """Uma linha por programa. coluna e titulo dizem quem oferece: o hospital ou a instituição."""
    t = pd.DataFrame({"Especialidade": r.especialidade, titulo: r[coluna], "Nota de corte": r.nota_corte, "Bônus no corte": r.corte_bonus.map({1: "*", 0: ""}),
                      "Último convocado": r.nota_ultimo, "Bônus no último": r.ultimo_bonus.map({1: "*", 0: ""}), "Convocados": r.qt_convocados, "Classificação da sociedade": r.classificacao_sociedade, "Cidade": r.municipio_uf, "Local de prática": r.cenario, "Tipo": r.tipo,
                      "Vagas": r.qt_vagas, "Aprovados na ampla": r.qt_ocupadas_ampla, "Lista de espera": r.qt_reserva, "Situação": r.situacao})
    tela = t.assign(**{"Nota de corte": [s if pd.isna(n) else nota(n) + b for n, b, s in zip(r.nota_corte, t["Bônus no corte"], r.situacao)],
                       "Último convocado": ["–" if pd.isna(n) else nota(n) + b for n, b in zip(r.nota_ultimo, t["Bônus no último"])], "Convocados": ["–" if pd.isna(n) else mil(n) for n in r.qt_convocados], "Classificação da sociedade": r.classificacao_sociedade.fillna("–")}).drop(columns=["Situação", "Bônus no corte", "Bônus no último"])
    st.dataframe(tela, hide_index=True, width="stretch", column_config={titulo: st.column_config.TextColumn(width="medium"), "Local de prática": st.column_config.TextColumn(width="medium"), "Nota de corte": st.column_config.TextColumn(width=125, alignment="right"),
                 "Último convocado": st.column_config.TextColumn(width=125, alignment="right", help="Menor nota entre os chamados da lista de espera, só da ampla concorrência."),
                 "Classificação da sociedade": st.column_config.TextColumn(width=175, help="Escalas diferentes: não compare uma sociedade com a outra. Na SBA, o 4º quartil é o mais alto. O traço não é nota ruim."),
                 "Convocados": st.column_config.TextColumn(width=95, alignment="right", help="Todos os chamados da lista de espera, também por cota e fora do prazo. Só aparece quando há nota do último.")})
    st.download_button("Baixar CSV", t.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), arquivo, "text/csv")


def pagina_hospitais():
    st.title("Hospitais do Enare")
    st.write("Notas de corte e do último convocado da residência médica em cada hospital (seleção 2025/2026) e vagas abertas na seleção seguinte (2026/2027), que ainda não tem nota.")
    r, v, h = carregar_residencia()
    a, b, c = st.columns(3)
    uf = a.selectbox("Estado", ["Todos"] + sorted(h.sg_uf.unique()), key="h_uf")
    h = filtrar(h, sg_uf=uf)
    cidade = b.selectbox("Cidade", ["Todas"] + sorted(h.municipio_uf.unique(), key=sem_acento), key=f"h_cid_{uf}")
    h = filtrar(h, municipio_uf=cidade)
    esp = c.selectbox("Especialidade", ["Todas"] + sorted(set(r.especialidade) | set(v.especialidade), key=sem_acento), key="h_esp")
    r, v = filtrar(r, especialidade=esp), filtrar(v, especialidade=esp)
    h = h[h.hospital_local.isin(r.hospital_local) | h.hospital_local.isin(v.hospital_local)]
    if h.empty:
        st.warning("Nenhum hospital combina com esses filtros.")
        return rodape(FONTE_ENARE)
    qual = st.selectbox("Hospital", ["Todos"] + list(h.hospital_local), key=f"h_hosp_{uf}_{cidade}_{esp}")
    h = filtrar(h, hospital_local=qual)
    r, v = r[r.hospital_local.isin(h.hospital_local)], v[v.hospital_local.isin(h.hospital_local)]
    m = st.columns(4)
    m[0].metric("Hospitais e instituições", mil(len(h)))
    m[1].metric("Programas 2025/2026", mil(len(r)))
    m[2].metric("Com nota de corte", mil(r.nota_corte.notna().sum()))
    m[3].metric("Vagas 2026/2027", mil(v.qt_vagas.sum()))
    if qual == "Todos":
        g = r.groupby("hospital_local").nota_corte.agg(["min", "max", "count"]).reindex(h.hospital_local)
        t = pd.DataFrame({"Hospital": h.hospital.values, "Cidade": h.municipio_uf.values, "Menor corte": g["min"].values, "Maior corte": g["max"].values, "Com nota de corte": g["count"].fillna(0).astype(int).values,
                          "Vagas 2026/2027": v.groupby("hospital_local").qt_vagas.sum().reindex(h.hospital_local, fill_value=0).values, "Edições": h.edicoes.values})
        com = set(r[r.corte_bonus == 1][["hospital_local", "nota_corte"]].itertuples(index=False, name=None))
        st.dataframe(t.assign(**{x: [nota(n) + "*" * ((k, n) in com) for k, n in zip(h.hospital_local, t[x])] for x in ("Menor corte", "Maior corte")}), hide_index=True, width="stretch", column_config={
            "Hospital": st.column_config.TextColumn(width="large"), "Menor corte": st.column_config.TextColumn(alignment="right"), "Maior corte": st.column_config.TextColumn(alignment="right")})
        arq = t.assign(**{"Bônus no " + x.lower(): ["*" if (k, n) in com else "" for k, n in zip(h.hospital_local, t[x])] for x in ("Menor corte", "Maior corte")})
        st.download_button("Baixar CSV", arq.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), "hospitais_enare.csv", "text/csv")
        st.caption("Menor e maior corte juntam programas diferentes do mesmo hospital: escolha um hospital para ver cada um. " + ORDEM)
    else:
        antes, depois = (qual in set(t.hospital_local) for t in carregar_residencia()[:2])
        st.subheader("Nota de corte e do último convocado, seleção 2025/2026")
        if r.empty and antes:
            st.info("Este hospital não teve programa dessa especialidade em 2025/2026.")
        elif r.empty:
            st.info("Este nome não aparece em 2025/2026, por isso não há nota. O hospital pode ter entrado agora ou ter mudado de nome.")
        else:
            tabela_residencia(r, "instituicao", "Instituição", "notas_do_hospital.csv")
        st.subheader("Vagas abertas, seleção 2026/2027")
        if v.empty and depois:
            st.info("Este hospital não oferece essa especialidade em 2026/2027.")
        elif v.empty:
            st.info("Este nome não aparece em 2026/2027. O hospital pode ter saído ou estar com o nome da universidade ou da secretaria.")
        else:
            st.dataframe(pd.DataFrame({"Especialidade": v.especialidade, "Vagas": v.qt_vagas, "Tipo": v.tipo, "Instituição": v.instituicao, "Local de prática": v.cenario}), hide_index=True, width="stretch")
        st.caption(ORDEM)
    st.markdown(LEIA + """

**Sobre os nomes.** Quando a fonte não diz o hospital, aparece a universidade, a secretaria ou o município. Um hospital pode ter nomes diferentes em cada edição.
Em 2026/2027, a cidade pode ser a da sede da instituição.""")
    rodape(FONTE_ENARE)


def pagina_residencia():
    st.title("Notas da residência médica")
    st.write("Para quem já se formou em Medicina. Nota de corte e nota do último convocado da lista de espera, por programa do Enare 2025/2026, a seleção nacional da Ebserh.")
    r = carregar_residencia()[0]
    a, b = st.columns(2)
    esp = a.selectbox("Especialidade", ["Todas"] + sorted(r.especialidade.unique(), key=sem_acento), key="r_esp")
    ies = b.selectbox("Instituição", ["Todas"] + sorted(r.instituicao.unique(), key=sem_acento), key="r_ies")
    c, d, e = st.columns(3)
    uf = c.selectbox("Estado", ["Todos"] + sorted(r.sg_uf.unique()), key="r_uf")
    cidade = d.selectbox("Cidade", ["Todas"] + sorted(filtrar(r, sg_uf=uf).municipio_uf.unique(), key=sem_acento), key=f"r_cid_{uf}")
    tipo = e.selectbox("Tipo", ["Todos"] + sorted(r.tipo.unique()), key="r_tipo", help="Acesso direto: só exige o diploma. Os outros exigem uma residência anterior.")
    r = filtrar(r, especialidade=esp, instituicao=ies, sg_uf=uf, municipio_uf=cidade, tipo=tipo)
    if r.empty:
        st.warning("Nenhum programa combina com esses filtros.")
        return rodape(FONTE_ENARE)
    m = st.columns(4)
    m[0].metric("Programas", mil(len(r)))
    m[1].metric("Instituições", mil(r.instituicao.nunique()))
    m[2].metric("Vagas", mil(r.qt_vagas.sum()))
    m[3].metric("Com nota do último convocado", mil(r.nota_ultimo.notna().sum()))
    tabela_residencia(r, "instituicao", "Instituição", "notas_residencia.csv")
    st.caption(ORDEM)
    st.markdown(LEIA)
    rodape(FONTE_ENARE)


# ---------------------------------------------------------------- Sociedades médicas
FONTE_SOC = "Fontes: site de cada sociedade, consultado em 26/12/2026; o endereço está na tabela. Elaboração própria, sem vínculo com as sociedades."


@st.cache_data
def carregar_sociedades():
    return tuple(pd.read_parquet(PASTA / f"{n}.parquet") for n in ("classificacao_sociedades", "sociedades"))


def pagina_sociedades():
    st.title("Sociedades médicas")
    st.write("O que cada sociedade de especialidade publica sobre os serviços que formam especialistas: nota, nível ou só o credenciamento.")
    s, d = carregar_sociedades()
    a, b = st.columns(2)
    esp = a.selectbox("Especialidade", ["Todas"] + sorted(s.especialidade.unique(), key=sem_acento), key="s_esp")
    soc = b.selectbox("Sociedade", ["Todas"] + sorted(filtrar(s, especialidade=esp).sociedade.unique(), key=sem_acento), key=f"s_soc_{esp}")
    c, e, f = st.columns(3)
    tipo = c.selectbox("O que publica", ["Todos"] + sorted(s.tipo.unique()), key="s_tipo")
    uf = e.selectbox("Estado", ["Todos"] + sorted(s.uf.unique(), key=lambda u: (len(u) > 2, u)), key="s_uf", help="\"Não informado\": a lista da sociedade não diz o estado.")
    busca = f.text_input("Hospital ou cidade", key="s_busca", placeholder="Digite parte do nome")
    s = filtrar(s, especialidade=esp, sociedade=soc, tipo=tipo, uf=uf)
    if busca.strip():
        alvo = sem_acento(busca.strip())
        s = s[[alvo in sem_acento(f"{n} {k}") for n, k in zip(s.servico, s.cidade)]]
    m = st.columns(3)
    m[0].metric("Registros", mil(len(s)), help="Um serviço pode aparecer mais de uma vez: por especialidade, tipo de curso ou lista.")
    m[1].metric("Com nota ou nível", mil((s.tipo == "Com nota ou nível").sum()))
    m[2].metric("Sociedades", mil(s.sociedade.nunique()))
    if s.empty:
        st.warning("Nenhum serviço combina com esses filtros.")
    else:
        t = pd.DataFrame({"Especialidade": s.especialidade, "Serviço": s.servico, "Classificação": s.classificacao, "Sociedade": s.sociedade, "Cidade": s.cidade, "Estado": s.uf, "O que é": s.tipo, "Data ou validade": s.vigencia, "Fonte": s.url})
        st.dataframe(t, hide_index=True, width="stretch", column_config={"Serviço": st.column_config.TextColumn(width=330), "Classificação": st.column_config.TextColumn(width=210), "Fonte": st.column_config.LinkColumn(display_text="Abrir")})
        st.caption("Ordem alfabética, de propósito: não é ranking.")
    for x in filtrar(d, sociedade=soc)[lambda q: q.sociedade.isin(s.sociedade)].itertuples() if s.sociedade.nunique() <= 3 else ():
        st.markdown(f"**{x.sociedade}.** {x.como_ler}")
    st.markdown("""**Cuidados.** Cada sociedade usa uma escala própria: um "A" do CBR não vale o mesmo que um "A" da ABORL-CCF. "Credenciado" não é nota.
Quem não aparece não foi mal avaliado: pode não ter se inscrito ou não ter o mínimo de participantes. Os nomes estão como na fonte.""")
    st.subheader("O que achamos em cada sociedade")
    st.dataframe(pd.DataFrame({"Sociedade": d.sociedade, "Especialidades": d.especialidades, "Resultado": d.resultado, "Como ler": d.como_ler, "Site": d.site}).sort_values("Sociedade", key=lambda q: q.map(sem_acento)), hide_index=True, width="stretch",
                 column_config={"Como ler": st.column_config.TextColumn(width="large"), "Site": st.column_config.LinkColumn(display_text="Abrir")})
    rodape(FONTE_SOC)


# ---------------------------------------------------------------- Perguntas
LIMITE = 10          # perguntas por visita: cada uma tem custo
EXEMPLOS = ["Qual foi o conceito da UFMG em 2026?"] + ["Qual a nota de corte de Pediatria no Hospital Geral de Fortaleza?"] * consultas.TEM_ENARE + [
            "Em quais áreas a UFAM de Manaus ficou abaixo do Brasil?", "O que é faixa provável?"]


def chave():
    if os.environ.get("ANTHROPIC_API_KEY"):
        return os.environ["ANTHROPIC_API_KEY"]
    try:
        return st.secrets.get("ANTHROPIC_API_KEY")
    except FileNotFoundError:      # sem arquivo de segredos
        return None


def mostrar(r):
    """Frase, tabela, avisos e fonte de uma consulta: vêm dos dados, não da IA."""
    st.markdown(f"**Dos dados:** {r['resposta']}")
    if r["tabela"]:
        t = pd.DataFrame(r["tabela"]).drop(columns=["co_curso", "co_hospital"], errors="ignore")
        st.dataframe(t.rename(columns=lambda s: s[:1].upper() + s[1:]), hide_index=True, width="stretch")
    st.caption(" ".join(r["avisos"] + [f"Fonte: {r['fonte']}."]))


def sem_ia():
    st.info("O assistente com IA está desligado: falta configurar a chave. As consultas abaixo funcionam sem ele.")
    tipos = {"Nota no Enamed": "resultado_enamed", "Acertos por área": "areas_do_curso", "Notas da residência": "nota_da_residencia", "Resumo do Brasil": "resumo_grupo"}
    if not consultas.TEM_ENARE:
        del tipos["Notas da residência"]
    tipo = tipos[st.radio("O que você quer saber?", list(tipos), horizontal=True, key="p_tipo")]
    op = {}
    if tipo == "nota_da_residencia":
        h = consultas.HOSPITAIS
        op["co_hospital"] = st.selectbox("Hospital", list(h.index), index=None, format_func=lambda k: h.hospital_local[k], placeholder="Digite o hospital ou a cidade", key="p_hosp")
        if op["co_hospital"] is None:
            return
        nome = h.hospital_local[op["co_hospital"]]
        tem = sorted({e for t in (consultas.RESIDENCIA, consultas.VAGAS_2026) for e in t[t.hospital_local == nome].especialidade}, key=sem_acento)
        esp = st.selectbox("Especialidade", ["Todas"] + tem, key=f"p_esp_{op['co_hospital']}")
        op["especialidade"], op["uf"] = None if esp == "Todas" else esp, None
    elif tipo != "resumo_grupo":
        op["co_curso"] = st.selectbox("Faculdade", list(CURSOS.index), index=None, format_func=lambda k: CURSOS.rotulo[k],
                                      placeholder="Digite a instituição, a sigla ou a cidade", key="p_curso")
        if op["co_curso"] is None:
            return
    if tipo in ("resultado_enamed", "resumo_grupo"):
        op["ano"] = st.selectbox("Ano", [2026, 2025], key="p_ano_" + tipo)
    try:
        r = consultas.executar(tipo, op)
    except consultas.Pedido as erro:
        return st.warning(str(erro))
    mostrar(r)


def pagina_perguntas():
    st.title("Pergunte aos dados")
    k = chave()
    if not k:
        sem_ia()
        return rodape(FONTE + (" " + FONTE_ENARE if consultas.TEM_ENARE else ""))
    import anthropic          # só quando há chave: o resto do painel não depende disto
    import assistente
    st.write("A IA escolhe uma consulta pronta e explica o resultado. O que aparece depois de \"Dos dados\" vem direto das planilhas.")
    st.caption("Não escreva dados pessoais. As perguntas são enviadas à Anthropic, que fornece a IA. Ela pode errar: se houver diferença, vale o trecho \"Dos dados\".")
    conversa = st.session_state.setdefault("conversa", [])
    for x in conversa:
        st.chat_message("user").write(x["pergunta"])
        with st.chat_message("assistant"):
            st.write(x["texto"].replace("*", "\\*"))      # o asterisco é a marca do bônus, não itálico
            for r in x["resultados"]:
                mostrar(r)
    pedido = None
    if not conversa:
        for i, (col, ex) in enumerate(zip(st.columns(len(EXEMPLOS)), EXEMPLOS)):
            if col.button(ex, key=f"ex_{i}", width="stretch"):
                pedido = ex
    if st.session_state.get("feitas", 0) >= LIMITE:
        st.info(f"Você chegou ao limite de {LIMITE} perguntas por visita.")
        return rodape(FONTE + (" " + FONTE_ENARE if consultas.TEM_ENARE else ""))
    pedido = st.chat_input("Escreva sua pergunta", max_chars=400) or pedido
    if pedido:
        st.session_state["feitas"] = st.session_state.get("feitas", 0) + 1      # conta também a que falha: ela pode ter custo
        try:
            with st.spinner("Consultando os dados..."):
                r = assistente.perguntar(anthropic.Anthropic(api_key=k, timeout=60), pedido, [(x["pergunta"], x["texto"]) for x in conversa[-4:]])
        except assistente.Falha as erro:
            st.error(str(erro))
        else:
            conversa.append({"pergunta": pedido, **r})
            st.rerun()
    rodape(FONTE + (" " + FONTE_ENARE if consultas.TEM_ENARE else ""))


# ---------------------------------------------------------------- Como ler
def pagina_metodo():
    n = CURSOS.nivel_area.value_counts()
    st.title("Como ler este painel")
    st.markdown(f"""
**O que é oficial.** Conceito, participantes e proficientes de 2025 e 2026 vêm das planilhas do Inep.

**O que é estimativa nossa.** Todo o diagnóstico por área.

**Proficiente.** Concluinte com nota igual ou maior que 60. O conceito depende do percentual de proficientes:
1 (menos de 40%), 2 (40% a 60%), 3 (60% a 75%), 4 (75% a 90%) e 5 (90% ou mais). Deduzimos esses cortes dos próprios
dados; eles reproduzem os 342 conceitos divulgados.

**Faixa provável.** Intervalo de 95% (Wilson para proficientes). Mostra a variação esperada em turmas parecidas.
Não inclui erro na separação dos concluintes.

**Por que não há ranking.** Em 329 dos 342 cursos, a faixa provável alcança mais de um conceito. A posição exata enganaria.

**Diagnóstico por área.** Confiança alta em {n['alta']} cursos, média em {n['média']} e oculto em {n['oculto']}.
Só vale para 2026: as áreas da prova mudaram entre as edições.

**Nota de corte da residência.** É a menor nota de quem ocupou vaga da ampla concorrência em cada programa do Enare 2025/2026.
Vale para entrar na residência, depois de formado, e não diz nada sobre a faculdade. A seleção 2026/2027 ainda não tem nota: mostramos só as vagas.

**Nota do último convocado.** É a menor nota entre as pessoas da ampla concorrência chamadas da lista de espera até 31/03/2026.
Cruzamos a lista final do Enare com as convocações publicadas por instituição e guardamos só o total por programa, sem dados de pessoas.

**Assistente de perguntas.** A IA não vê o banco nem faz contas: escolhe uma consulta pronta e explica o resultado.
Um número que não aparece na consulta é barrado, mas a IA ainda pode errar. Por isso o painel mostra sempre o trecho "Dos dados".

**O que estes dados não provam.** Qualidade de um médico, qualidade geral do ensino ou a causa de um resultado.

**Diferença conhecida.** Somando os cursos com resultado publicado em 2025, chegamos a 67,6% de proficientes; em dezembro de 2026 foi divulgado 66,9%.
Ainda não sabemos a causa.
""")
    rodape()


P_AREAS = st.Page(pagina_areas, title="Áreas", url_path="areas")
st.navigation([st.Page(pagina_brasil, title="Brasil", default=True),
               st.Page(pagina_curso, title="Meu curso", url_path="curso"), P_AREAS,
               *([st.Page(pagina_hospitais, title="Hospitais do Enare", url_path="hospitais"),
                  st.Page(pagina_residencia, title="Notas da residência", url_path="notas-da-residencia")] if consultas.TEM_ENARE else []),
               *([st.Page(pagina_sociedades, title="Sociedades médicas", url_path="sociedades")] if consultas.TEM_SOCIEDADES else []),
               st.Page(pagina_perguntas, title="Perguntas", url_path="perguntas"),
               st.Page(pagina_metodo, title="Como ler", url_path="como-ler")], position="top").run()
