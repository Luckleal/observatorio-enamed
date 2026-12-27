"""Nota de corte da residência médica no Enare 2025/2026 (Ebserh e FGV), por programa.

A lista oficial traz nome, inscrição e nascimento de cada pessoa. Sem argumento, ela é baixada em uma pasta temporária e apagada no fim.
Se você passar uma pasta, apague os PDFs depois. O projeto guarda só o resultado por programa, da ampla concorrência. Notas das cotas ficam fora: os grupos são pequenos e o dado é sensível.
Nota de corte = menor nota final entre quem ocupou vaga da ampla concorrência depois da 3ª oportunidade de escolha.
Uso, na raiz: notas_residencia.py [pasta com ad.pdf e pre.pdf já baixados]"""
import collections, hashlib, pathlib, re, sys, tempfile, unicodedata, urllib.request
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
import pymupdf

RAIZ = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://storage.googleapis.com/website-enare-2025/assets/docs/"
LISTAS = {"ad": ("cand-med-ad/terceira-janela-medica_acesso.pdf", "dda1f57ca7795df99468cea7811531e0fde46abcc44826cfe18f418b8fa49b0b"),
          "pre": ("cand-med/terceira-janela-medica.pdf", "d7d65eee46667a7df1b6020d1ca00fd34f5c8822dc5504db610fa684d02067bf")}
PESSOA = re.compile(r"\d{12}\s.*?(\d{1,4},\d\d)\s+\d\d/\d\d/\d{4}\s+(Ampla|Reserva|PNP|PCD|Ind\w+|Quilombola)\b")
PROVA = re.compile(r"\b\d{12}\s+(\d+[.,]\d+)\s")
TIPO = re.compile(r"(ACESSO DIRETO|PRÉ-REQUISITO|ÁREA DE ATUAÇÃO|ANO ADICIONAL) - (.+)")


PEQUENAS = {"de", "da", "do", "das", "dos", "e", "em", "a", "o", "para", "com", "por", "ao", "no", "na"}
SIGLAS = set("""ii iii iv xxiii r3 r4 s/a ufpr ufmg ufms ufu ufpel uff ufcg ufpb ufrn ufpe ufma fmp unifase inca aiamis hupe uerj hsl ses sms smsa humap ebserh hc afecc hsrc
    funcipe hpm crie mg ms sa ideges apac""".split())
# Erros de digitação e acentos que faltam na tabela oficial. Só a grafia muda: o nome continua o mesmo.
GRAFIA = {"Municippal": "Municipal", "Instututo": "Instituto", "Hospítal": "Hospital", "Hosptal": "Hospital", "Estadua ": "Estadual ", "Estacia": "Estância", "Mosdesto": "Modesto",
          "Dr. joão": "Dr. João", "Evangilina": "Evangelina", "Saude": "Saúde", "Misericordia": "Misericórdia", "Municipio": "Município", "Associacao": "Associação", "Missionaria": "Missionária",
          "Tatui": "Tatuí", "Marilia": "Marília", "Paraiba": "Paraíba", "Ortopedico": "Ortopédico", "Maternidade Santa Fe": "Maternidade Santa Fé", "Dra.Ruth": "Dra. Ruth"}
# O local de prática nomeia um hospital? Se não (bairro, rede, município), vale o nome da instituição.
HOSPITAL = re.compile(r"hosp|matern|santa casa|pronto socorro|psiqui|^instituto (de|do|central)|^centro de refer", re.I)
# O mesmo hospital com dois nomes na fonte, na mesma cidade
MESMO = {"Associação Igreja Adventista Missionária - AIAMIS": "Associação Igreja Adventista Missionária",
         "Hospital Regional do Cariri de Juazeiro do Norte": "Hospital Regional do Cariri", "Hospital Universitário Júlio Maria Bandeira de Mello": "Hospital Universitário Júlio Bandeira",
         "Serviço Social Autônomo Hospital Metropolitano Doutor Celio de Castro": "Hospital Metropolitano Doutor Célio de Castro",
         "Santa Casa de Misericórdia de Sobral - SCMS": "Santa Casa de Misericórdia de Sobral", "Santa Casa de Misericórdia de Sobral/ Universidade Federal do Ceará": "Santa Casa de Misericórdia de Sobral"}
OUTRA_UF = {"Araporã": "MG"}          # a fonte dá o estado da sede (GO), mas a prática é do outro lado da divisa
SEM_CIDADE = "Error loading cities"          # erro da própria tabela oficial, só no Hospital Metropolitano (BA); a cidade vem do mapa oficial de 2026/2027


def nome(s):
    return " ".join(w.lower() if i and w.lower() in PEQUENAS else w.capitalize() for i, w in enumerate(s.split()))


def chave(s):
    s = "".join(c for c in unicodedata.normalize("NFD", str(s)) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s.lower())


def arrumar(s):
    """Tira as maiúsculas só de quem veio todo em maiúsculas e corrige erros de digitação da fonte."""
    s = " ".join(str(s).split())
    if s == s.upper():
        s = re.sub(r"([/(\"-])(\w)", lambda m: m[1] + m[2].upper(), nome(s))
        s = re.sub(r"\bS/A\b|\w+", lambda m: m[0].upper() if m[0].lower() in SIGLAS else m[0], s, flags=re.I)
    for errado, certo in GRAFIA.items():
        s = re.sub(rf"\b{re.escape(errado)}" + ("" if errado.endswith(" ") else r"\b"), certo, s)
    return s


def tem_bonus(linha, final):
    """A nota final é 10 vezes a da prova; acima disso, tem os 10% do edital (residência em MFC ou Provab: a lista não diz qual).
    Vale a conta, e não a coluna "Bonificação", que erra em poucas linhas."""
    return final > 10 * float(PROVA.search(linha)[1].replace(",", ".")) + 0.5


def linhas(args):
    """Texto de cada linha da página, na ordem de leitura."""
    arquivo, inicio, fim = args
    saida = []
    with pymupdf.open(arquivo) as d:
        for p in range(inicio, min(fim, len(d))):
            alturas = collections.defaultdict(list)
            for x in d[p].get_text("words"):
                alturas[round((x[1] + x[3]) / 6)].append(x)
            saida += [" ".join(x[4] for x in sorted(alturas[k])) for k in sorted(alturas)]
    return saida


def ler(arquivo):
    """Uma linha por pessoa, só com programa, nota final e tipo de vaga: nada que a identifique sai daqui."""
    with pymupdf.open(arquivo) as d:
        partes = [(arquivo, i, i + 100) for i in range(0, len(d), 100)]
    with ProcessPoolExecutor(6) as p:
        texto = [l for parte in p.map(linhas, partes) for l in parte]
    saida, campo, inst, cen, prog, pessoas = [], None, "", "", None, 0
    for l in texto:
        if l.startswith("INSTITUIÇÃO :"):
            campo, inst, cen, prog = "i", l[13:].strip(), "", None
        elif l.startswith("CENÁRIO :"):
            campo, cen = "c", l[9:].strip()
        elif m := TIPO.match(l):
            campo, prog = "p", (m[1], m[2].strip())
        elif l.startswith(("NOTA DA PROVA", "NOME", "Página", "OBJETIVA", "OPORTUNIDADE")):
            campo = None if prog else campo
        elif re.search(r"\b\d{12}\b", l):
            m, campo = PESSOA.search(l), None
            assert m and prog and inst, "linha fora do formato esperado"
            pessoas += 1
            final = float(m[1].replace(",", "."))
            saida.append((inst, cen, *prog, final, m[2], tem_bonus(l, final)))
        elif campo:      # nome longo que continua na linha de baixo
            if campo == "i": inst += " " + l
            elif campo == "c": cen += " " + l
            else: prog = (prog[0], prog[1] + " " + l)
    return pd.DataFrame(saida, columns=["inst", "cen", "tipo", "esp", "nota", "vaga", "bonus"])


def main():
    with tempfile.TemporaryDirectory() as t:
        pasta = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else t)
        partes = []
        for n, (url, sha) in LISTAS.items():
            f = pasta / f"{n}.pdf"
            if not f.exists():
                urllib.request.urlretrieve(BASE + url, f)
            assert hashlib.sha256(f.read_bytes()).hexdigest() == sha, f"{n}: a lista oficial mudou; confira antes de usar"
            partes.append(ler(str(f)))
        x = pd.concat(partes, ignore_index=True)
    v = pd.concat([pd.read_csv(RAIZ / f"dados/brutos/residencia/enare_2025_vagas_{n}.csv", sep=";", encoding="utf-8-sig") for n in ("medica-ad", "medica")], ignore_index=True)
    k = ["k_inst", "k_cen", "k_tipo", "k_esp"]
    for d, cols in ((x, ["inst", "cen", "tipo", "esp"]), (v, ["Instituição", "CenárioPratica", "Tipo de Residência", "Especialidade"])):
        for a, b in zip(k, cols):
            d[a] = d[b].map(chave)
    n_linhas = len(v)
    v = v[v["Vagas Ofertadas Total"] > 0]
    # Programas iguais em tudo aparecem em mais de uma linha: a lista de resultados não os separa, então as vagas são somadas
    v["cidade"] = v["Cidade Cenário de Pratica"].fillna(v.Cidade).replace(SEM_CIDADE, "Lauro de Freitas")      # a da prática, não a da sede
    assert set(v.loc[v.Cidade == SEM_CIDADE, "Instituição"]) <= {"HOSPITAL METROPOLITANO - SA"}, "outra cidade com erro na fonte"
    assert (v.groupby(k).cidade.nunique() == 1).all(), "programa somado em cidades diferentes"
    g = v.groupby(k).agg(sg_uf=("UF", "first"), municipio=("cidade", "first"), qt_linhas=("cidade", "size"), instituicao=("Instituição", "first"), cenario=("CenárioPratica", "first"),
                         tipo=("Tipo de Residência", "first"), especialidade=("Especialidade", "first"), qt_vagas=("Vagas Ofertadas Total", "sum"), qt_vagas_ampla=("Vagas Ampla Concorrência", "sum"))
    r = x.groupby(k).agg(qt_reserva=("vaga", lambda s: int((s == "Reserva").sum())))
    r = r.join(x[x.vaga == "Ampla"].groupby(k).nota.agg(nota_corte="min", qt_ocupadas_ampla="size"))
    ampla = x[x.vaga == "Ampla"]
    r = r.join(ampla[ampla.bonus].groupby(k).nota.min().rename("com_bonus"))
    # Quando só o local de prática difere entre as duas fontes, liga pela instituição, pelo tipo e pela especialidade (par único dos dois lados)
    sem_r, sem_g = r[~r.index.isin(g.index)].reset_index(), g[~g.index.isin(r.index)].reset_index()
    par = sem_r.merge(sem_g, on=["k_inst", "k_tipo", "k_esp"], suffixes=("", "_g"))
    par = par[~par.duplicated(["k_inst", "k_tipo", "k_esp"], keep=False)]
    troca = {(p.k_inst, p.k_cen, p.k_tipo, p.k_esp): (p.k_inst, p.k_cen_g, p.k_tipo, p.k_esp) for p in par.itertuples()}
    r.index = pd.MultiIndex.from_tuples([troca.get(i, i) for i in r.index], names=k)
    fora = r[~r.index.isin(g.index)]
    d = g.join(r)
    d["situacao"] = "Com nota"
    d.loc[d.nota_corte.isna(), "situacao"] = "Sem aprovado na ampla concorrência"
    d.loc[d.qt_reserva.isna(), "situacao"] = "Ninguém escolheu"
    inteiras = ["qt_reserva", "qt_ocupadas_ampla"]
    d[inteiras] = d[inteiras].fillna(0).astype(int)
    d["corte_bonus"] = (d.nota_corte == d.pop("com_bonus")).astype(int)      # 1 = alguém com essa nota teve bônus: vira asterisco na tela
    d = d.reset_index(drop=True)
    for c in ("instituicao", "cenario", "municipio", "especialidade"):
        d[c] = d[c].map(arrumar)
    d["sg_uf"] = d.municipio.map(OUTRA_UF).fillna(d.sg_uf)
    d["tipo"] = d.tipo.str.strip().str.capitalize()
    d["municipio_uf"] = d.municipio + "/" + d.sg_uf
    d["hospital"] = [re.sub(r" - [^-]+/[A-Z]{2}$", "", c) if HOSPITAL.search(c) else i for c, i in zip(d.cenario, d.instituicao)]
    d["hospital"] = d.hospital.replace(MESMO)
    d["hospital_local"] = d.hospital + ", " + d.municipio_uf
    d["cenario"] = d.cenario.where(d.cenario.map(chave) != d.instituicao.map(chave), "Na própria instituição")
    varios = d.qt_linhas > 1          # a tabela separa pela observação (ênfase ou cidade), mas a lista de resultados não
    d.loc[varios, "cenario"] += " (reúne " + d.qt_linhas[varios].astype(str) + " programas)"
    d = d.drop(columns="qt_linhas")
    d.insert(0, "edicao", "2025/2026")
    assert d.nota_corte.dropna().between(500, 1000).all() and d.drop(columns="nota_corte").notna().all().all()
    assert not d.astype(str).apply(lambda c: c.str.contains("error|loading", case=False)).any().any(), "mensagem de erro da fonte virou dado"
    d = d.sort_values(["especialidade", "tipo", "instituicao", "cenario"], ignore_index=True)
    d.to_parquet(RAIZ / "painel/dados/notas_residencia.parquet", index=False)
    d.to_csv(RAIZ / "powerbi/dados/notas_residencia.csv", index=False, encoding="utf-8")
    print(f"{len(x)} pessoas lidas (não guardadas); {n_linhas} linhas de vagas; {len(troca)} ligadas sem o local; {len(fora)} sem vaga na tabela oficial (só lista de espera)")
    print(fora.reset_index()[k].to_string() if len(fora) else "")
    print(d.situacao.value_counts().to_string(), d[["qt_vagas", "qt_vagas_ampla", "qt_ocupadas_ampla", "qt_reserva"]].sum().to_string(), d.instituicao.nunique(), d.especialidade.nunique(), d.municipio_uf.nunique(), d.nota_corte.sum(), sep="\n")
    if (RAIZ / "docs/pesquisa/nota_ultimo_convocado_2025_2026.xlsx").exists():      # repõe a nota do último convocado, que as telas usam
        import ultimo_convocado
        ultimo_convocado.main()
    else:
        print("Falta a nota do último convocado: rode convocados_reserva.py e ultimo_convocado.py antes de abrir os painéis.")
    return x, d


if __name__ == "__main__":
    main()
