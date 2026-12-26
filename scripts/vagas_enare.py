"""Hospitais aderidos ao Enare 2026/2027 e a ligação com as notas de corte de 2025/2026.

Lê o mapa de vagas oficial (FGV, só vagas: nenhum dado de pessoas) e o resultado de notas_residencia.py, que roda antes.
A edição 2026/2027 ainda não tem nota de corte. Os nomes mudam entre as edições: só ligamos quando é claramente o mesmo hospital.
Uso, na raiz: vagas_enare.py"""
import json, re
import pandas as pd
from notas_residencia import HOSPITAL, MESMO as MESMO_2025, OUTRA_UF, RAIZ, arrumar, chave

TIPO = {"acesso-direto": "Acesso direto", "pre-requisito": "Pré-requisito", "area-de-atuacao": "Área de atuação", "ano-adicional": "Ano adicional"}
# Nome em 2026/2027 -> nome em 2025/2026. Siglas entre parênteses ou no fim já são ignoradas na comparação.
MESMO = {
    "AFECC-Hospital Santa Rita de Cássia": "Associação Feminina de Educação e Combate ao Câncer - AFECC, mantenedora do Hospital Santa Rita de Cássia - HSRC",
    "Associação Portuguesa de Beneficência - Hospital Infante Dom Henrique de São José do Rio Preto/SP": "Associação Portuguesa de Beneficência",
    "Hospital e Maternidade São Vicente de Paulo": "Hospital e Maternidade São Vicente de Paulo, Itapipoca (CE)", "Hospital do Súburbio": "Hospital do Subúrbio / Prodal Saúde", "Ciaps Hospital Adauto Botelho": "Centro Integrado de Assistência Psicossocial Adauto Botelho",
    "Complexo do Hospital de Clínicas da UFPR": "Universidade Federal do Paraná - Complexo Hospital de Clínicas",
    "Escola Nacional de Saúde Pública/Fiocruz": "Escola Nacional de Saúde Pública", "Hospital Cassems Dourados": "Hospital Cassems de Dourados",
    "Hospital de Referencia Estadual de Alta Complexidade Dr Carlos Macieira": "Hospital Dr. Carlos Macieira", "Hospital Dr. Juvêncio Mattos": "Hospital Infantil Dr. Juvêncio Matos",
    "Hospital e Maternidade Dona Regina Siqueira Campos (HMDR)": "Hospital e Maternidade Dona Regina - HMDR", "Bloco 3 do Hospital Escola da UFPel - HU Brasil": "Hospital Escola da UFPel-EBSERH",
    "Hospital Escola da UFPel - HU Brasil": "Hospital Escola da UFPel-EBSERH", "Hospital Estadual de Urgência Emergência - HEUE": 'Hospital Estadual de Urgência e Emergência "São Lucas"',
    "Hospital Geral de Palmas Dr. Francisco Ayres (HGP)": "Hospital Geral de Palmas - HGP", "Hospital Geral de Roraima Rubens de Souza Bento": "Hospital Geral de Roraima",
    "Hospital Macrorregional Dr. Ruth Noleto": "Hospital Macrorregional Dra. Ruth Noleto", "Hospital Regional de Cáceres Dr Antonio Fontes": "Hospital Regional de Cáceres",
    "Hospital Universitário Alcides Carneiro": "Hospital Universitário Alcides Carneiro/UFCG", "Hospital Universitário Onofre Lopes da UFRN": "Hospital Universitário Onofre Lopes da Universidade Federal do Rio Grande do Norte",
    "HOSPITAL UNIVERSITÁRIO MARIA APARECIDA PEDROSSIAN - Humap-UFMS/HU Brasil": "Hospital Universitário Maria Aparecida Pedrossian - HUMAP-UFMS/EBSERH",
    "Instituto de Ginecologia - UFRJ": "Instituto de Ginecologia da UFRJ", "Maternidade Escola": "Maternidade Escola da UFRJ", "Prefeitura Municipal de Sinop": "Municipal Prefeitura Municipal de Sinop",
    "Maternidade Professor José Maria de Magalhães Netto - MPJMMN": "Maternidade de Referência Prof. José Maria de Magalhães Netto"}

# A fonte dá a cidade da sede da instituição, mas o próprio registro cita a da prática
CIDADE = {"EMCM-Currais Novos": "Currais Novos", "EMCM-Caicó": "Caicó", "de Uruguaiana": "Uruguaiana", "Macrorregional de Caxias": "Caxias", "Lindalva Ferreira": "Araporã", "DE TRÊS LAGOAS": "Três Lagoas"}


def base(s):
    """Nome sem siglas no fim nem entre parênteses, para comparar as edições."""
    return chave(re.sub(r"(\s+[-–]\s+[A-Z][\w/-]*[A-Z][\w/-]*)+$", "", re.sub(r"\([^)]*\)", "", s)))


def main():
    r = pd.read_parquet(RAIZ / "painel/dados/notas_residencia.parquet")
    j = pd.DataFrame(json.loads((RAIZ / "dados/brutos/residencia/enare_2026_vagas.json").read_text(encoding="utf-8")))
    j = j[j.tipoResidencia == "medica"].copy()
    j["instituicao"] = j.instituicao.map(arrumar)
    j["cenario"] = j.cenarioPratica.str.strip().where(j.cenarioPratica.str.strip() != "", j.instituicao).map(arrumar)
    pelo_local = j.cenario.map(lambda s: bool(HOSPITAL.search(s)))
    j["hospital"] = j.cenario.where(pelo_local, j.instituicao)
    dita = j.hospital.str.extract(r" - ((?!Hosp)[^-/]+)/[A-Z]{2}$")[0]                    # cidade escrita no próprio nome
    dita = dita.fillna(j.observacoes.str.extract(r"munic[ií]pio: *([^/;.]+)/[A-Z]{2}")[0].str.strip().where(pelo_local))
    dita = dita.fillna(j.observacoes.str.extract(r"munic[ií]pio de ([^/;.]+?) ?[-/] ?[A-Z]{2}\b")[0])
    dita = dita.fillna(j.observacoes.str.extract(r"na cidade de ([^/;.]+)/[A-Z]{2}\b")[0])
    for trecho, cidade in CIDADE.items():
        achou = j.cenarioPratica.str.contains(trecho, regex=False)
        assert achou.any(), trecho
        dita = dita.mask(achou, cidade)
    # Dois hospitais com o mesmo nome no estado: o de Macaé não é o de Volta Redonda
    dita = dita.mask(j.instituicao.str.contains("Macaé") & j.cenario.str.contains("São João Batista"), "Macaé")
    j["uf"] = dita.map(OUTRA_UF).fillna(j.uf)
    dita = dita.fillna(j.cenario.str.extract(r"^Município de (.+)/[A-Z]{2}$")[0])
    j["hospital"] = j.hospital.str.replace(r" - (?!Hosp)[^-/]+/[A-Z]{2}$", "", regex=True)
    de_para = {chave(a): b for a, b in MESMO.items()}
    usados = {k for k in de_para if (j.hospital.map(chave) == k).any()}
    assert usados == set(de_para) and set(MESMO.values()) <= set(r.hospital), (set(de_para) - usados, set(MESMO.values()) - set(r.hospital))
    de_para = {**{chave(a): b for a, b in MESMO_2025.items()}, **de_para}
    j["hospital"] = [de_para.get(chave(h), h) for h in j.hospital]
    # Mesmo nome e mesmo estado: vale a grafia e, quando ela é única, a cidade da edição anterior (em 2026/2027 a fonte traz muitas vezes a cidade da sede)
    antes = r.assign(b=r.hospital.map(base)).groupby(["b", "sg_uf"]).agg(nome=("hospital", "first"), n=("hospital", "nunique"), cidade=("municipio", "first"), nc=("municipio", "nunique"))
    assert (antes.n == 1).all(), antes[antes.n > 1]
    cidades = r.assign(b=r.hospital.map(base)).groupby(["b", "sg_uf"]).municipio.agg(set)
    nomes, onde = [], []
    for h, uf, m, d in zip(j.hospital, j.uf, j.municipio.map(arrumar), dita):
        k = (base(h), uf)
        m = d if isinstance(d, str) else m
        if k in antes.index:
            h = antes.nome[k]
            if not isinstance(d, str) and m not in cidades[k] and antes.nc[k] == 1:
                m = antes.cidade[k]
        nomes.append(h); onde.append(m)
    j["hospital"], j["municipio"] = nomes, onde
    # Dois nomes que só mudam na sigla ou no acento dentro de 2026/2027 viram um
    j["hospital"] = j.groupby([j.hospital.map(base), "uf"]).hospital.transform("first")
    v = pd.DataFrame({"edicao": "2026/2027", "sg_uf": j.uf, "municipio": j.municipio, "municipio_uf": j.municipio + "/" + j.uf, "hospital": j.hospital, "hospital_local": j.hospital + ", " + j.municipio + "/" + j.uf,
                      "instituicao": j.instituicao, "cenario": j.cenario.where(j.cenario.map(chave) != j.instituicao.map(chave), "Na própria instituição"),
                      "especialidade": j.programa.str.strip(), "tipo": j.tipoAcesso.map(TIPO), "qt_vagas": j.vagasOfertadas})
    grafia = dict(zip(r.especialidade.map(chave), r.especialidade))
    v["especialidade"] = [grafia.get(chave(e), arrumar(e)) for e in v.especialidade]
    assert v.notna().all().all() and not v.astype(str).apply(lambda c: c.str.contains("error|loading", case=False)).any().any()
    v = v.sort_values(["hospital_local", "especialidade", "tipo", "instituicao", "cenario"], ignore_index=True)
    v.insert(0, "id", range(1, len(v) + 1))          # a fonte repete programas iguais (ênfases): cada linha continua separada
    h = pd.concat([r[["hospital_local", "hospital", "municipio_uf", "sg_uf"]], v[["hospital_local", "hospital", "municipio_uf", "sg_uf"]]]).drop_duplicates("hospital_local")
    a, b = h.hospital_local.isin(r.hospital_local), h.hospital_local.isin(v.hospital_local)
    h["edicoes"] = ["Nas duas edições" if x and y else "Nome só em 2025/2026" if x else "Nome só em 2026/2027" for x, y in zip(a, b)]
    h = h.sort_values("hospital_local", key=lambda s: s.map(chave), ignore_index=True)
    for nome, d in (("vagas_enare_2026", v), ("hospitais_enare", h)):
        d.to_parquet(RAIZ / f"painel/dados/{nome}.parquet", index=False)
        d.to_csv(RAIZ / f"powerbi/dados/{nome}.csv", index=False, encoding="utf-8")
    print(len(v), "programas", int(v.qt_vagas.sum()), "vagas", v.instituicao.nunique(), "instituições", v.hospital_local.nunique(), "hospitais"); print(h.edicoes.value_counts().to_string())
    return v, h


if __name__ == "__main__":
    main()
