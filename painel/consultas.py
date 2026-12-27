"""Consultas prontas do assistente. Só elas leem os dados; a IA escolhe qual usar e com quais opções.
Cada consulta devolve um dicionário: resposta (texto com os números), tabela (linhas), avisos e fonte. Nada aqui chama a internet."""
import difflib
import pathlib
import re
import unicodedata

import pandas as pd

PASTA = pathlib.Path(__file__).parent / "dados"
F_INEP = "Inep, Conceito Enade Medicina 2025 e Conceito Enamed 2026"
F_AREA = "Estimativa do projeto com microdados do Enamed 2026 (Inep)"
F_ENARE = "Ebserh e FGV, resultado final do Enare 2025/2026 e mapa de vagas do Enare 2026/2027; classificação: sites do CBR, SBA, SBCT e ABORL-CCF"
MAX_LINHAS = 40


class Pedido(ValueError):
    """Pedido que os dados não conseguem atender; a mensagem explica o motivo."""


def sem_acento(s):
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip()


def nome_proprio(s):
    menores = {"de", "da", "do", "das", "dos", "e", "em", "a", "o", "para"}
    return " ".join(p if i and p in menores else p.capitalize() for i, p in enumerate(s.lower().split()))


def num(v, casas=1):
    return f"{v:.{casas}f}".replace(".", ",")


def mil(v):
    return f"{int(v):,}".replace(",", ".")


def palavras(s):
    return re.findall(r"[a-z0-9]+", sem_acento(s))


CURSOS = pd.read_parquet(PASTA / "cursos.parquet")
AREAS = pd.read_parquet(PASTA / "areas.parquet")
# Os arquivos do Enare não vão para o repositório. Sem eles, o painel esconde as telas de residência.
TEM_ENARE = all((PASTA / f"{n}.parquet").exists() for n in ("notas_residencia", "vagas_enare_2026", "hospitais_enare"))
TEM_SOCIEDADES = all((PASTA / f"{n}.parquet").exists() for n in ("classificacao_sociedades", "sociedades"))
if TEM_ENARE:
    RESIDENCIA = pd.read_parquet(PASTA / "notas_residencia.parquet")          # Enare 2025/2026, com nota
    VAGAS_2026 = pd.read_parquet(PASTA / "vagas_enare_2026.parquet")          # Enare 2026/2027, ainda sem nota
    HOSPITAIS = pd.read_parquet(PASTA / "hospitais_enare.parquet")
    HOSPITAIS.index = range(1, len(HOSPITAIS) + 1)
_nome25 = CURSOS[CURSOS.nu_ano == 2025].dropna(subset=["no_ies"]).drop_duplicates("co_ies").set_index("co_ies").no_ies


def _grafia(co_ies, no_ies):
    """A planilha de 2026 perdeu acentos: quando só o acento muda, vale a grafia de 2025."""
    if not isinstance(no_ies, str):
        return "Instituição sem nome na base"
    antigo = _nome25.get(co_ies)
    return nome_proprio(antigo if antigo and sem_acento(antigo) == sem_acento(no_ies) else no_ies)


CURSOS["nome"] = [_grafia(i, n) for i, n in zip(CURSOS.co_ies, CURSOS.no_ies)]
CURSOS["sigla"] = [s if isinstance(s, str) and s != "-" and sem_acento(s) != sem_acento(n) else "" for s, n in zip(CURSOS.sg_ies, CURSOS.nome)]
FICHA = CURSOS.sort_values("nu_ano").drop_duplicates("co_curso", keep="last").set_index("co_curso")
FICHA["rotulo"] = FICHA.nome + FICHA.sigla.map(lambda s: f" ({s})" if s else "") + ", " + FICHA.no_municipio + "/" + FICHA.sg_uf
FICHA["rotulo"] += [f", código {k}" if r else "" for k, r in FICHA.duplicated("rotulo", keep=False).items()]
_busca = {k: set(palavras(f"{n} {s} {m} {u}")) for k, n, s, m, u in zip(FICHA.index, FICHA.nome, FICHA.sigla, FICHA.no_municipio, FICHA.sg_uf)}
_frase = {k: " " + " ".join(palavras(f"{n} {s} {m} {u}")) + " " for k, n, s, m, u in zip(FICHA.index, FICHA.nome, FICHA.sigla, FICHA.no_municipio, FICHA.sg_uf)}
_vazias = {"de", "da", "do", "das", "dos", "e", "em", "a", "o", "na", "no", "faculdade", "medicina", "curso", "campus"}


def _pc(v):
    return num(100 * float(v)) + "%"


def _brasil(ano):
    v = CURSOS[(CURSOS.nu_ano == ano) & CURSOS.qt_proficientes.notna()]
    return int(v.qt_proficientes.sum()), int(v.qt_participantes.sum()), len(v)


def _saida(resposta, fonte, tabela=(), avisos=()):
    return {"resposta": resposta, "tabela": list(tabela), "avisos": list(avisos), "fonte": fonte}


def _ano(ano, anos):
    if ano not in anos:
        raise Pedido(f"Só há dados de {', '.join(map(str, anos))}.")


def _curso(co_curso):
    if co_curso not in FICHA.index:
        raise Pedido("Código de curso fora do projeto. Procure a faculdade pelo nome primeiro.")
    return FICHA.loc[co_curso]


# ---------------------------------------------------------------- Consultas
def buscar_faculdade(texto):
    alvo = [p for p in palavras(texto) if p not in _vazias] or palavras(texto)
    if not alvo:
        raise Pedido("Escreva o nome, a sigla ou a cidade.")
    achados = [k for k, b in _busca.items() if all(p in b for p in alvo)]
    # “São Paulo” não pode trazer Paulo Afonso com São Francisco: se alguém tem a expressão inteira, valem só esses
    inteira = " " + " ".join(palavras(texto)) + " "
    achados = [k for k in achados if inteira in _frase[k]] or achados
    if len(alvo) == 1:       # “puc” também acha PUCPR e PUCRS
        achados += [k for k, s in FICHA.sigla.items() if k not in achados and sem_acento(s).startswith(alvo[0])]
    if not achados:
        achados = [k for k, b in _busca.items() if all(any(q.startswith(p) for q in b) or difflib.get_close_matches(p, b, 1, .85) for p in alvo)]
    colada = "".join(palavras(texto))      # “PUC-SP” é a sigla PUCSP, não uma PUC qualquer em SP
    achados = [k for k, s in FICHA.sigla.items() if "".join(palavras(s)) == colada] or achados
    f = FICHA.loc[achados].sort_values("rotulo", key=lambda s: s.map(sem_acento))
    linhas = [{"co_curso": int(k), "faculdade": r.rotulo, "categoria": r.no_categoria} for k, r in f.head(MAX_LINHAS).iterrows()]
    if not linhas:
        return _saida(f"Nenhum curso de medicina do projeto combina com “{texto}”.", F_INEP)
    n = len(f)
    na_cidade = int(f.no_municipio.map(lambda m: palavras(m) == palavras(texto)).sum())
    extra = f" Ficam na cidade: {na_cidade}. Os outros têm “{texto}” no nome." if 0 < na_cidade < n else ""
    return _saida(f"{n} curso{'s' if n > 1 else ''} de medicina {'combinam' if n > 1 else 'combina'} com “{texto}”.{extra}", F_INEP, linhas,
                  [f"A lista mostra só os primeiros {MAX_LINHAS}."] if n > MAX_LINHAS else [])


def resultado_enamed(co_curso, ano=2026):
    _ano(ano, (2025, 2026))
    f = _curso(co_curso)
    d = CURSOS[(CURSOS.co_curso == co_curso) & (CURSOS.nu_ano == ano)]
    if d.empty:
        return _saida(f"{f.rotulo}: o curso não aparece no resultado de {ano}.", F_INEP)
    c = d.iloc[0]
    if pd.isna(c.pc_proficientes):
        return _saida(f"{f.rotulo}: sem resultado publicado em {ano}.", F_INEP, avisos=["Não ter resultado publicado não significa resultado ruim."])
    pr, pa, _ = _brasil(ano)
    br = pr / pa
    leitura = ("acima do Brasil" if c.pc_ic_inferior > br else "abaixo do Brasil" if c.pc_ic_superior < br else "sem diferença clara em relação ao Brasil")
    avisos = ["A faixa provável mostra quanto o percentual poderia variar com uma turma parecida."]
    if c.qt_participantes < 30:
        avisos.insert(0, f"Turma pequena: {int(c.qt_participantes)} participantes. Poucos alunos mudam bastante o percentual.")
    conceito = "sem conceito" if pd.isna(c.co_conceito) else f"conceito {int(c.co_conceito)}"
    return _saida(f"{f.rotulo}, {ano}: {conceito}; {int(c.qt_proficientes)} de {int(c.qt_participantes)} concluintes proficientes ({_pc(c.pc_proficientes)}). "
                  f"Faixa provável: {_pc(c.pc_ic_inferior)} a {_pc(c.pc_ic_superior)}. Brasil: {_pc(br)}. Leitura: {leitura}.", F_INEP, avisos=avisos)


def areas_do_curso(co_curso):
    f = _curso(co_curso)
    g = AREAS[AREAS.co_curso == co_curso].sort_values("nr_area")
    if g.empty:
        return _saida(f"{f.rotulo}: não há estimativa por área para este curso.", F_AREA,
                      avisos=["Isso acontece em turma muito pequena ou quando os dados públicos não separam concluintes e 4º ano com segurança."])
    c = CURSOS[(CURSOS.co_curso == co_curso) & (CURSOS.nu_ano == 2026)].iloc[0]
    pequena = pd.isna(c.qt_participantes) or c.qt_participantes < 30
    linhas = [{"área": r.no_area, "curso": num(r.pc) + "%", "Brasil": num(r.pc_brasil) + "%", "leitura": "turma pequena" if pequena else r.leitura} for r in g.itertuples()]
    avisos = ["Estimativa do projeto, não é dado oficial. São só 10 a 16 questões por área."]
    if pequena:
        texto = "turma pequena, use as áreas só como pista"
        avisos.insert(0, "Turma com menos de 30 participantes: não dá para dizer se uma área está acima ou abaixo.")
    else:
        por = {q: [r.no_area for r in g.itertuples() if r.leitura == q] for q in ("abaixo", "acima")}
        texto = "; ".join(f"{q} do Brasil em {', '.join(v)}" for q, v in por.items() if v) or "nenhuma área com diferença clara para o Brasil"
    return _saida(f"{f.rotulo}, 2026: {texto}.", F_AREA, linhas, avisos)


def _notas(v):
    return "sem nota" if pd.isna(v) else num(v, 2)


def _marca(r, coluna, sinal, v):
    """Nota com asterisco quando já inclui o bônus de 10%."""
    return _notas(v) + "*" * bool(((r[coluna] == v) & (r[sinal] == 1)).any())


SIGLAS = {"inca": "nacional cancer", "unb": "universidade brasilia", "uftm": "triangulo mineiro", "ufu": "federal uberlandia", "hub": "universitario brasilia", "hgf": "geral fortaleza",
          "hias": "infantil albert sabin", "hucff": "clementino fraga", "ufrj": "federal rio janeiro", "ufc": "federal ceara", "ufpb": "federal paraiba", "ufs": "federal sergipe", "ufpi": "federal piaui",
          "ufma": "federal maranhao", "ufrn": "federal rio grande norte", "uff": "federal fluminense", "ufal": "federal alagoas", "ufes": "federal espirito santo", "ufba": "federal bahia", "ufpe": "federal pernambuco"}


def buscar_hospital(texto):
    alvo = [p for p in palavras(texto) if p not in {"de", "da", "do", "das", "dos", "e", "em", "a", "o", "na", "no"}]
    if not alvo:
        raise Pedido("Escreva o nome do hospital ou a cidade.")
    busca = {k: set(palavras(h)) for k, h in HOSPITAIS.hospital_local.items()}
    achados = [k for k, b in busca.items() if all(p in b for p in alvo)]
    if set(alvo) & set(SIGLAS):          # soma os hospitais que a fonte escreve por extenso
        extenso = [q for p in alvo for q in SIGLAS.get(p, p).split()]
        achados = sorted({*achados, *(k for k, b in busca.items() if all(p in b for p in extenso))})
    inteira = " " + " ".join(palavras(texto)) + " "
    achados = [k for k in achados if inteira in " " + " ".join(palavras(HOSPITAIS.hospital_local[k])) + " "] or achados
    if not achados:
        achados = [k for k, b in busca.items() if all(any(q.startswith(p) for q in b) or (len(p) > 4 and difflib.get_close_matches(p, b, 1, .85)) for p in alvo)]
    if not achados:
        return _saida(f"Nenhum hospital do Enare combina com “{texto}”.", F_ENARE, avisos=["Seleções próprias, como USP e SUS-SP, não estão no projeto. Tente também o nome da universidade ou da cidade."])
    f = HOSPITAIS.loc[achados]
    linhas = [{"co_hospital": int(k), "nome": r.hospital_local, "edições": r.edicoes} for k, r in f.head(MAX_LINHAS).iterrows()]
    n = len(f)
    return _saida(f"{n} {'hospitais ou instituições combinam' if n > 1 else 'hospital ou instituição combina'} com “{texto}”.", F_ENARE, linhas,
                  [f"A lista mostra só os primeiros {MAX_LINHAS}."] if n > MAX_LINHAS else [])


def nota_da_residencia(co_hospital=None, especialidade=None, uf=None):
    """co_hospital é o número dado por buscar_hospital. Sem ele, a pergunta precisa de uma especialidade."""
    r, v, onde = RESIDENCIA, VAGAS_2026, []
    if co_hospital is None and not especialidade:
        raise Pedido("Diga o hospital ou a especialidade.")
    if co_hospital is not None:
        if co_hospital not in HOSPITAIS.index:
            raise Pedido("Hospital fora do projeto. Procure pelo nome primeiro.")
        nome = HOSPITAIS.hospital_local[co_hospital]
        r, v = r[r.hospital_local == nome], v[v.hospital_local == nome]
        onde.append(nome)
        if uf and HOSPITAIS.sg_uf[co_hospital] != uf:
            raise Pedido(f"Esse hospital fica em {HOSPITAIS.sg_uf[co_hospital]}, não em {uf}.")
    if uf:
        r, v = r[r.sg_uf == uf], v[v.sg_uf == uf]
        onde.append(uf)
    if especialidade:
        nomes = sorted(set(RESIDENCIA.especialidade) | set(VAGAS_2026.especialidade))
        alvo = [p for p in palavras(especialidade) if p not in {"de", "da", "do", "e", "em"}]
        achou = [n for n in nomes if sem_acento(n) == sem_acento(especialidade)] or [n for n in nomes if alvo and all(any(w.startswith(p) for w in palavras(n)) for p in alvo)]
        if not achou:
            raise Pedido(f"Especialidade “{especialidade}” não encontrada no Enare.")
        r, v = r[r.especialidade.isin(achou)], v[v.especialidade.isin(achou)]
        onde.append(achou[0] if len(achou) == 1 else f"“{especialidade}”")
    onde = ", ".join(onde)
    futuro = (f" Na edição 2026/2027, ainda sem nota, há {mil(v.qt_vagas.sum())} vaga{'s' if v.qt_vagas.sum() != 1 else ''}." if len(v)
              else " Não achamos vagas com esse nome na edição 2026/2027.")
    if r.empty:
        return _saida(f"{onde}: não há programa no Enare 2025/2026 com esse nome, então não há nota de corte.{futuro}", F_ENARE,
                      avisos=["O hospital pode ter mudado de nome ou aparecer com o nome da universidade."])
    n = len(r)
    corte_de, ultimo_de = (lambda v: _marca(r, "nota_corte", "corte_bonus", v)), (lambda v: _marca(r, "nota_ultimo", "ultimo_bonus", v))
    linhas = [{"especialidade": x.especialidade, "hospital": x.hospital_local, "tipo": x.tipo, "local de prática": x.cenario, "nota de corte": x.situacao if pd.isna(x.nota_corte) else _notas(x.nota_corte) + "*" * x.corte_bonus,
               "nota do último convocado": "sem nota" if pd.isna(x.nota_ultimo) else _notas(x.nota_ultimo) + "*" * x.ultimo_bonus,
               "classificação da sociedade": "sem classificação" if pd.isna(x.classificacao_sociedade) else x.classificacao_sociedade,
               "convocados da lista de espera": "não informado" if pd.isna(x.qt_convocados) else int(x.qt_convocados), "vagas": int(x.qt_vagas), "aprovados na ampla": int(x.qt_ocupadas_ampla), "lista de espera": int(x.qt_reserva)} for x in r.head(MAX_LINHAS).itertuples()]
    avisos = ["Nota da ampla concorrência depois da 3ª oportunidade.",
              "Último convocado: menor nota da ampla concorrência entre os chamados da lista de espera até 31/03/2026. Não prevê a próxima edição.",
              "Convocados: todos os chamados da lista de espera, também por cota, fora do prazo ou muito à frente da fila; esses não definem a nota.",
              "“Sem nota” do último: ninguém foi chamado ou não há nota pelas regras do projeto.",
              "O asterisco (*) marca a nota que já inclui o bônus de 10%, ou seja, 10% a mais para quem concluiu residência em Medicina de Família e Comunidade ou participou do Provab. A lista oficial não diz qual dos dois, e parte vem de decisão judicial provisória.",
              "Classificação da sociedade: achamos nota ou nível só em CBR, SBA, SBCT e ABORL-CCF (esta de 2023). Na SBA, o 4º quartil é o mais alto, e não elegível não é reprovação. As escalas não se comparam, e ficar sem classificação não é nota ruim.",
              "A nota não mede a qualidade do hospital.",
              "Em 2026/2027, a cidade pode ser a da sede da instituição, e não a do hospital."]
    if n > MAX_LINHAS:
        avisos.append(f"A tabela mostra {MAX_LINHAS} de {n} linhas.")
    if n == 1:
        x, l = r.iloc[0], linhas[0]
        corte = "sem nota de corte (" + x.situacao.lower() + ")" if pd.isna(x.nota_corte) else "nota de corte " + corte_de(x.nota_corte)
        ultimo = "Sem nota do último convocado." if pd.isna(x.nota_ultimo) else f"Nota do último convocado da lista de espera: {ultimo_de(x.nota_ultimo)}. Convocados da lista, contando cotas: {int(x.qt_convocados)}."
        texto = f"{x.especialidade}, {x.hospital_local}, Enare 2025/2026: {corte}. {ultimo} Vagas: {l['vagas']}. Aprovados na ampla concorrência: {l['aprovados na ampla']}."
    else:
        com, ult = r.nota_corte.dropna(), r.nota_ultimo.dropna()
        texto = f"{onde}, Enare 2025/2026: {n} programas" + ("" if com.empty else f", nota de corte {corte_de(com.min())}" + ("" if len(com) == 1 else " em todos os que têm nota") if com.min() == com.max() else f", com notas de corte de {corte_de(com.min())} a {corte_de(com.max())}") + "."
        texto += (" Nenhum com nota do último convocado." if ult.empty else f" Nota do último convocado: {ultimo_de(ult.min())}" + ("" if ult.min() == ult.max() else f" a {ultimo_de(ult.max())}") + f", em {mil(len(ult))} {'programas' if len(ult) > 1 else 'programa'}.") + " Veja a tabela."
    return _saida(texto + futuro, F_ENARE, linhas, avisos)


def resumo_grupo(ano=2026, uf=None, categoria=None):
    _ano(ano, (2025, 2026))
    d = CURSOS[CURSOS.nu_ano == ano]
    onde = []
    if uf:
        uf = uf.strip().upper()
        if uf not in set(d.sg_uf):
            raise Pedido("Estado sem curso na base. Use a sigla, como SP.")
        d = d[d.sg_uf == uf]
        onde.append(uf)
    if categoria:
        nomes = {sem_acento(x): x for x in d.no_categoria.unique()}
        if sem_acento(categoria) not in nomes:
            raise Pedido("Categoria não encontrada nesse grupo. Existem: " + ", ".join(sorted(nomes.values())) + ".")
        d = d[d.no_categoria == nomes[sem_acento(categoria)]]
        onde.append(nomes[sem_acento(categoria)])
    v = d[d.qt_proficientes.notna()]
    nome = ", ".join(onde) or "Brasil"
    if v.empty:
        return _saida(f"{nome}, {ano}: nenhum curso com resultado publicado.", F_INEP)
    q = v.co_conceito.dropna().astype(int).value_counts()
    linhas = [{"conceito": i, "cursos": int(q.get(i, 0))} for i in range(1, 6)]
    pr, pa = int(v.qt_proficientes.sum()), int(v.qt_participantes.sum())
    avisos = ["Comparar grupos não prova causa: o perfil dos alunos também muda."] if onde else []
    if len(v) < 5:
        avisos.append("Grupo com menos de 5 cursos: evite tirar conclusões.")
    if ano == 2025:
        avisos.append("Em 2025 a soma dos cursos dá um percentual um pouco diferente do divulgado pelo Inep.")
    return _saida(f"{nome}, {ano}: {mil(pr)} de {mil(pa)} participantes proficientes ({num(100 * pr / pa)}%), em {len(v)} cursos com resultado publicado. "
                  f"Sem resultado publicado: {len(d) - len(v)}.", F_INEP, linhas, avisos)


TEMAS = {
    "proficiente": "Proficiente é o concluinte com nota igual ou maior que 60 no Enamed.",
    "conceito": "O conceito vai de 1 a 5 e depende do percentual de proficientes: 1 (menos de 40%), 2 (40% a 60%), 3 (60% a 75%), 4 (75% a 90%) e 5 (90% ou mais). O projeto deduziu esses cortes dos próprios dados.",
    "faixa_provavel": "A faixa provável é um intervalo de 95%: mostra quanto o percentual poderia variar com uma turma parecida. O conceito oficial não muda por causa dela.",
    "areas": "O resultado por área é estimativa do projeto, só para 2026. O arquivo do Inep mistura concluintes e alunos do 4º ano, e as áreas mudaram de 2025 para 2026.",
    "nota_da_residencia": "A nota de corte da residência é a menor nota de quem ocupou vaga da ampla concorrência no Enare 2025/2026, depois da 3ª oportunidade de escolha. A escala vai de 0 a 1.000. A nota do último convocado é a menor entre as pessoas da ampla concorrência chamadas da lista de espera (cadastro reserva) até 31/03/2026. A seleção 2026/2027 ainda não tem nota. O projeto não tem nota de corte para entrar na graduação.",
    "sem_ranking": "O projeto não faz ranking de faculdades. Em quase todos os cursos a faixa provável alcança mais de um conceito, então a posição exata enganaria.",
    "limites": "Os dados não medem a qualidade de um médico nem a qualidade geral do ensino, e não mostram a causa de um resultado.",
}


def explicar(tema):
    if tema not in TEMAS:
        raise Pedido("Tema desconhecido.")
    return _saida(TEMAS[tema], F_ENARE if tema == "nota_da_residencia" else F_INEP)


UFS, CATEGORIAS = sorted(CURSOS.sg_uf.unique()), sorted(CURSOS.no_categoria.unique())
_cod = {"type": "integer", "description": "Código do curso de medicina da faculdade, obtido em buscar_faculdade."}


def _nulo(tipo, desc, **k):
    return {"anyOf": [{"type": tipo, **k}, {"type": "null"}], "description": desc}


def _ferramenta(f, desc, **props):
    return f, {"name": f.__name__, "description": desc, "strict": True,
               "input_schema": {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}}


CONSULTAS = {f.__name__: (f, d) for f, d in (
    _ferramenta(buscar_faculdade, "Procura cursos de medicina do projeto por nome, sigla ou cidade e devolve o código co_curso. Use antes de qualquer consulta sobre uma faculdade. "
                "Se vier mais de uma e a pergunta não disser qual, pergunte.", texto={"type": "string", "description": "Nome, sigla ou cidade, sem outras palavras. Ex.: UFMG; USP Ribeirão Preto."}),
    _ferramenta(resultado_enamed, "Resultado oficial de um curso de medicina no Enamed: conceito, proficientes, faixa provável e comparação com o Brasil.",
                co_curso=_cod, ano={"type": "integer", "enum": [2025, 2026]}),
    _ferramenta(areas_do_curso, "Estimativa de acertos por área da medicina em um curso, só 2026.", co_curso=_cod),
    _ferramenta(buscar_hospital, "Procura hospitais e instituições que oferecem residência médica no Enare, por nome ou cidade, e devolve o número do hospital. Use antes de nota_da_residencia quando a pergunta citar um hospital. "
                "Se vier mais de um e a pergunta não disser qual, pergunte.", texto={"type": "string", "description": "Nome do hospital ou cidade. Ex.: Hospital Geral de Fortaleza."}),
    _ferramenta(nota_da_residencia, "Nota de corte e nota do último convocado da lista de espera (cadastro reserva) na residência médica no Enare 2025/2026, e vagas de 2026/2027. Não serve para entrar na graduação.",
                co_hospital=_nulo("integer", "Número obtido em buscar_hospital, ou null."), especialidade=_nulo("string", "Especialidade, ou null para todas do hospital. Ex.: Pediatria."),
                uf=_nulo("string", "Sigla do estado, ou null.", enum=sorted(HOSPITAIS.sg_uf.unique()) if TEM_ENARE else UFS)),
    _ferramenta(resumo_grupo, "Totais do Enamed no Brasil, em um estado ou em uma categoria de instituição, e quantos cursos há em cada conceito.",
                ano={"type": "integer", "enum": [2025, 2026]}, uf=_nulo("string", "Sigla do estado, ou null para todos.", enum=UFS), categoria=_nulo("string", "Categoria, ou null para todas.", enum=CATEGORIAS)),
    _ferramenta(explicar, "Explica um conceito ou limite do projeto. Use sem_ranking quando pedirem a melhor, a pior ou uma ordem de faculdades.", tema={"type": "string", "enum": list(TEMAS)}),
) if TEM_ENARE or f not in (buscar_hospital, nota_da_residencia)}


def executar(nome, opcoes):
    """Confere as opções antes de rodar. Consulta desconhecida ou opção errada vira Pedido."""
    if nome not in CONSULTAS:
        raise Pedido("Consulta desconhecida.")
    f, desc = CONSULTAS[nome]
    props = desc["input_schema"]["properties"]
    tipos = {"integer": int, "string": str, "boolean": bool, "null": type(None)}
    if not isinstance(opcoes, dict) or set(opcoes) - set(props):
        raise Pedido("Opções inválidas.")
    for k, v in opcoes.items():
        ok = any(type(v) is tipos[s["type"]] and ("enum" not in s or v in s["enum"]) for s in props[k].get("anyOf", [props[k]]))
        if not ok:
            raise Pedido(f"Valor inválido em {k}.")
    try:
        return f(**opcoes)
    except TypeError:
        raise Pedido("Faltou uma opção.") from None
