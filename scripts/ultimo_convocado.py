"""Leva para os painéis a nota do último convocado da reserva (Enare 2025/2026), a partir da planilha de convocados_reserva.py.

A planilha só tem totais por programa: nenhum dado de pessoas. Rode depois de notas_residencia.py e de convocados_reserva.py.
Programa com convocado mas sem nota fica vazio nas duas colunas, igual a quem não chamou ninguém: a tela não pode deixar deduzir cota.
A Lista de Espera Nacional não entra: a fonte não diz o local de prática nem o programa. Ela continua na planilha."""
import re
import pandas as pd
from notas_residencia import RAIZ, chave

NOVAS = ["nota_ultimo", "qt_convocados", "ultimo_bonus"]


def main():
    r = pd.read_parquet(RAIZ / "painel/dados/notas_residencia.parquet").drop(columns=NOVAS, errors="ignore")
    p = pd.read_excel(RAIZ / "docs/pesquisa/nota_ultimo_convocado_2025_2026.xlsx", sheet_name="Por instituição")
    p = p[~p["Local de prática"].str.startswith("Lista de Espera Nacional")].reset_index(drop=True)
    sem_soma = lambda s: chave(re.sub(r" \(reúne \d+ (filas|programas)\)$", "", s))
    k = ["k_inst", "k_tipo", "k_esp", "k_cen"]
    for d, cols in ((r, ["instituicao", "tipo", "especialidade", "cenario"]), (p, ["Instituição", "Tipo", "Especialidade", "Local de prática"])):
        for a, b in zip(k, cols):
            d[a] = d[b].map(sem_soma)
    assert not r.duplicated(k).any() and not p.duplicated(k).any(), "programa repetido"
    onde = {t: i for i, t in enumerate(r[k].itertuples(index=False, name=None))}
    p["alvo"] = [onde.get(t) for t in p[k].itertuples(index=False, name=None)]
    # Só o nome do local difere entre as fontes: liga quando sobra um único par de cada lado
    livres = r[~r.index.isin(p.alvo.dropna())]
    falta = p[p.alvo.isna()]
    for i, l in falta.iterrows():
        mesmo = lambda d: d[(d[k[:3]] == l[k[:3]]).all(axis=1)]
        a, b = mesmo(livres), mesmo(falta)
        a = a[a.qt_reserva == l["Na reserva"]]
        if len(a) == len(b) == 1:
            p.loc[i, "alvo"] = a.index[0]
    fora = p[p.alvo.isna()]
    p = p.dropna(subset="alvo").astype({"alvo": int}).set_index("alvo")
    assert p.index.is_unique
    # Prova da ligação: corte e tamanho da reserva precisam ser os mesmos nas duas bases
    corte = r.nota_corte.reindex(p.index)
    assert ((corte == p["Corte na 3ª oportunidade"]) | (corte.isna() & p["Corte na 3ª oportunidade"].isna())).all(), "corte diferente"
    assert (r.qt_reserva.reindex(p.index) == p["Na reserva"]).all(), "reserva diferente"
    r["nota_ultimo"], r["qt_convocados"] = p["Nota do último convocado"].astype(float), p["Convocados da reserva"].astype("Int64")
    r["ultimo_bonus"] = p["Bônus no último"].eq("*").reindex(r.index, fill_value=False).astype(int)
    r = r.drop(columns=k)
    assert r.nota_ultimo.dropna().between(500, 1000).all() and (r.nota_ultimo.isna() == r.qt_convocados.isna()).all()
    r.to_parquet(RAIZ / "painel/dados/notas_residencia.parquet", index=False)
    r.to_csv(RAIZ / "powerbi/dados/notas_residencia.csv", index=False, encoding="utf-8")
    print(f"{r.nota_ultimo.notna().sum()} programas com nota do último; {r.qt_convocados.sum()} convocados; soma {r.nota_ultimo.sum()}; {len(falta) - len(fora)} ligados sem o local; {len(fora)} fora da tabela de vagas")
    print(fora[["Especialidade", "Tipo", "Instituição", "Local de prática", "Na reserva", "Convocados da reserva", "Nota do último convocado"]].to_string())


if __name__ == "__main__":
    main()
