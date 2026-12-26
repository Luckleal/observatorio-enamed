"""Validação estatística do Observatório Enamed. Só lê os brutos e imprime agregados.

Uso: uv run --no-project --python 3.11 --with pandas --with openpyxl python -I scripts/validacao_estatistica.py <RAIZ>
Não liga arquivos por aluno: usa apenas agregados por CO_CURSO.
"""
import sys, pathlib
import numpy as np, pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 200, "display.max_columns", 40)
RAIZ = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[1])
B = RAIZ / "dados/brutos"
AREAS = ["Clínica Médica", "Pediatria", "Cirurgia Geral", "Ginecologia e Obstetrícia",
         "Medicina da Família e Comunidade", "Saúde Coletiva", "Saúde Mental"]
CORTE = 20271          # conclusão até 2027/1
Z = 1.959964


def titulo(t): print(f"\n=== {t} ===")
def num(s): return pd.to_numeric(s.str.replace(",", "."), errors="coerce")


def le(ano, n):
    nome = f"microdados_enade_{ano}_arq{n}.txt"
    f = next(p for p in (B / ano / "extraido").rglob("*.txt") if p.name.lower() == nome)
    return pd.read_csv(f, sep=";", encoding="utf-8-sig", dtype=str, na_values=[".", "", " "])


def arq3(ano):
    d = le(ano, 3)
    d["nt"], d["fim"] = num(d.NT_GER), num(d.NU_ANO_CURSO) * 10 + num(d.IN_SEMESTRE_CURSO)
    for k in [k for k in d if k.startswith("QT_ACERTO")]:
        d[k] = num(d[k])
    return d


def contagens(x, idx):
    f = lambda y: y.groupby("CO_CURSO").size().reindex(idx, fill_value=0)
    return pd.DataFrame({"insc": f(x), "part": f(x[x.TP_PRES == "555"]), "prof": f(x[x.nt >= 60])})


def wilson(k, n):
    p = k / n; m = 1 + Z**2 / n
    c = (p + Z**2 / (2 * n)) / m
    h = Z * np.sqrt(p * (1 - p) / n + Z**2 / (4 * n**2)) / m
    return c - h, c + h


def itens_por_area(d):
    """Deduz quantos itens válidos cada área tem: resolve acertos por área = soma dos itens certos."""
    A = [k for k in d if k.startswith("QT_ACERTO")]
    x = d[(d.TP_PRES == "555") & d.DS_VT_ACE_OBJ.notna()]
    out = {}
    for cad, y in x.groupby("CO_CADERNO"):
        M = np.array([list(s) for s in y.DS_VT_ACE_OBJ])
        val = np.isin(M, ["0", "1"]).all(axis=0)
        X = (M[:, val] == "1").astype(float); Y = y[A].to_numpy(float)
        C, _, posto, _ = np.linalg.lstsq(X, Y, rcond=None)
        ok = posto == val.sum() and np.abs(X @ C - Y).max() < 1e-6 and np.allclose(C, C.round(), atol=1e-6)
        out[cad] = (len(y), int(val.sum()), C.sum(0).round().astype(int).tolist() if ok else None)
    return out


# ---------------------------------------------------------------- dados
c = pd.read_excel(B / "conceito/conceito_enamed_2026.xlsx", dtype={"Código do Curso": str})
c = c[c["Nome da IES¹"].notna()].set_index("Código do Curso")
of = c.iloc[:, [13, 14, 15, 17]].copy(); of.columns = ["insc", "part", "prof", "faixa"]
for k in ("insc", "part", "prof"): of[k] = pd.to_numeric(of[k], errors="coerce")
a, d = le("2026", 1), arq3("2026")
tp = pd.crosstab(a.CO_CURSO, a.TP_INSCRICAO).rename(columns={"1": "n1", "3": "n3"})
com = of.index[of.part.notna()]          # cursos com conceito

titulo("1. REPRODUÇÃO 2026")
print("ARQ1:", tp.sum().to_dict(), "| cursos planilha", len(of), "| com resultado", len(com), "| SC", len(of) - len(com))
print("inscritos planilha == TP_INSCRICAO=1 do ARQ1 em", int((of.insc == tp.n1.reindex(of.index)).sum()), "cursos")
print("oficial:", int(of.prof.sum()), "/", int(of.part.sum()), "=", round(of.prof.sum() / of.part.sum(), 4))
g = contagens(d[d.fim <= CORTE], of.index)
for k in ("insc", "part", "prof"):
    print(f"corte global 2027/1: {k} igual em {(g[k] == of[k]).sum()} de {of[k].notna().sum()} cursos com valor; "
          f"soma {g[k].sum()} x oficial {int(of[k].sum())}")
print("todos os três iguais:", int((g == of[["insc", "part", "prof"]]).all(axis=1).sum()))
print("com nota exatamente 60,0 (todos os 57.880):", int((d.nt == 60).sum()))

titulo("2. CORTE POR CURSO (ajusta só com n de concluintes do ARQ1; part/prof ficam para teste)")
fim = {}; exato = {}; falso = []
for k, x in d[d.CO_CURSO.isin(of.index)].groupby("CO_CURSO"):
    n1, n3 = tp.n1[k], tp.n3[k]
    ac = x.fim.value_counts().sort_index().cumsum()
    if n3 == 0: f = ac.index[-1]                      # só há concluintes: nada a separar
    elif CORTE in ac.index and ac[CORTE] == n1: f = CORTE
    elif (x.fim <= CORTE).sum() == n1: f = CORTE
    elif (ac == n1).any(): f = ac.index[ac == n1][0]
    else:                                             # quase exato (até 3 e 3%) ou volta ao global
        f = (ac - n1).abs().idxmin(); e0 = abs(ac[f] - n1)
        if e0 > min(3, .03 * n1) or abs((x.fim <= CORTE).sum() - n1) <= e0: f = CORTE
    fim[k] = f; exato[k] = (x.fim <= f).sum() == n1
    if n3 > 0:                                        # acaso: algum corte acerta um n errado (n1 +- 1..10)?
        falso.append(np.mean([(ac == n1 + s).any() for s in range(-10, 11) if s and n1 + s > 0]))
fim, exato = pd.Series(fim), pd.Series(exato)
sel = d[d.fim <= d.CO_CURSO.map(fim)]
p = contagens(sel, of.index)
for k in ("insc", "part", "prof"):
    print(f"corte por curso: {k} igual em {(p[k] == of[k]).sum()} de {of[k].notna().sum()}; soma {p[k].sum()}; "
          f"erro absoluto somado {int((p[k] - of[k]).abs().sum())} (global: {int((g[k] - of[k]).abs().sum())})")
dif = (p - of[["insc", "part", "prof"]])
glob = (g.insc == of.insc)
triv = tp.n3.reindex(of.index) == 0
novos = exato & ~glob.reindex(exato.index)
print("cursos recuperados além do global:", int(novos.sum()), "| desses, sem 4º ano (triviais):", int((novos & triv).sum()))
r = dif.loc[novos[novos].index.intersection(com)]
print("  teste nos recuperados com resultado: part ok", int((r.part == 0).sum()), "prof ok", int((r.prof == 0).sum()), "de", len(r),
      "| falhou:", ", ".join(r.index[(r.part != 0) | (r.prof != 0)]))
print("chance média de um corte acertar por acaso um n errado próximo:", round(np.mean(falso), 4))
e = dif.loc[com].loc[exato.reindex(com) & ~triv.reindex(com)]
fal = int(((e.part != 0) | (e.prof != 0)).sum())
print(f"n exato e com 4º ano misturado: {len(e)} cursos; falham em part ou prof: {fal}")
ok3 = (dif.loc[com] == 0).all(axis=1)
base = com[ok3 & ~triv.reindex(com)]
lim = sel[sel.CO_CURSO.isin(base) & sel.nt.notna()]
resto = d.drop(sel.index); resto = resto[resto.CO_CURSO.isin(base) & resto.nt.notna()]
pc, pq = (lim.nt >= 60).mean(), (resto.nt >= 60).mean()
print(f"proficientes: grupo concluinte {pc:.3f}, grupo 4º ano {pq:.3f}; "
      f"uma troca 1x1 passaria despercebida em ~{pc * pq + (1 - pc) * (1 - pq):.2f} dos casos")

titulo("3. 2025")
d5 = arq3("2025"); v5 = d5[d5.nt.notna()]
print("linhas", len(d5), "| TP_PRES=555", int((d5.TP_PRES == "555").sum()), "| com nota", len(v5),
      "| >=60", int((v5.nt >= 60).sum()), "=", round((v5.nt >= 60).mean(), 4))
print("notas próximas do corte:", v5[v5.nt.between(58, 62)].nt.value_counts().sort_index().to_dict())
print("% com corte em 58:", round((v5.nt >= 58).mean(), 4), "| em 59,2:", round((v5.nt >= 59.2).mean(), 4), "| em 61,1:", round((v5.nt >= 61.1).mean(), 4))
print("por conclusão até 2025/2:", round((v5[v5.fim <= 20252].nt >= 60).mean(), 4), "| até 2026/1:", round((v5[v5.fim <= 20261].nt >= 60).mean(), 4))
print("proficientes / inscritos:", round((v5.nt >= 60).sum() / len(d5), 4))
esp = [round(x * 39258) for x in (.6685, .6695)]
print("66,9% de 39.258 implica entre", esp, "proficientes; diferença", [int((v5.nt >= 60).sum()) - x for x in esp][::-1])

titulo("4. ITENS VÁLIDOS POR ÁREA (deduzidos dos vetores)")
den = {"2025": itens_por_area(d5), "2026": itens_por_area(d)}
for y, q in den.items():
    for cad, v in q.items(): print(y, "caderno", cad, "n", v[0], "itens", v[1], "por área", v[2])
D26 = den["2026"]["6"][2]; A = [k for k in d if k.startswith("QT_ACERTO")]
print("dicionário 2026 diz [16, 16, 14, 16, 15, 10, 10], soma 97; prova tem 94")

val = sel[sel.nt.notna() & sel[A[0]].notna() & sel.CO_CADERNO.isin(["6", "7"])]   # sem reaplicação e ausentes
pct = val[A] / np.array(D26) * 100
med = pct.groupby(val.CO_CURSO).mean(); nn = val.groupby("CO_CURSO").size()
ep = pct.groupby(val.CO_CURSO).std().div(np.sqrt(nn), axis=0)

titulo("4b. CONFIABILIDADE POR CURSO")
mx = dif.abs().max(axis=1); rel = mx / of.insc
zero = mx.eq(0) & of.part.notna()
alta = zero & (of.part >= 30)
media = ~alta & of.part.ge(20) & (zero | (mx.le(3) & rel.le(.03)))
nivel = pd.Series(np.select([alta, media], ["alta", "média"], "oculto"), index=of.index)
print(nivel.value_counts().to_dict(), "| participantes por nível", of.part.groupby(nivel).sum().astype(int).to_dict())
oc = of[nivel == "oculto"]
print("motivos do oculto: SC", int(oc.part.isna().sum()), "| <20 participantes", int((oc.part < 20).sum()),
      "| contagem não fecha", int((oc.part >= 20).sum()))
print("média: três totais exatos mas 20-29 participantes", int((media & zero).sum()), "| diferença até 3 e 3%", int((media & ~zero).sum()))
print("ocultos por contagem:", ", ".join(oc.index[oc.part >= 20]))
A_ok = nivel.index[nivel == "alta"]
va = val.CO_CURSO.isin(A_ok)
q4 = d.drop(sel.index); q4 = q4[q4.CO_CURSO.isin(A_ok) & q4.nt.notna() & q4.CO_CADERNO.isin(["6", "7"])]
print("reaplicação entre concluintes selecionados:", int((sel.CO_CADERNO.isin(["8", "9"]) & sel.nt.notna()).sum()))
tab = pd.DataFrame({"itens": D26, "média % (alta)": pct[va].mean().round(1).values,
    "4º ano %": (q4[A] / np.array(D26) * 100).mean().round(1).values,
    "p10 cursos": med.loc[A_ok].quantile(.1).round(1).values, "p90 cursos": med.loc[A_ok].quantile(.9).round(1).values,
    "margem 95% mediana (pp)": (Z * ep.loc[A_ok]).median().round(1).values}, index=AREAS)
print(tab.to_string())
print("ausente contado como zero, efeito na média nacional (pp):",
      round((sel[A[0]].fillna(0) / D26[0] * 100).mean() - (sel[sel.nt.notna()][A[0]] / D26[0] * 100).mean(), 1))
nac = pct[va].mean()
def bh_n(pv):
    pv = np.sort(np.asarray(pv)); i = np.nonzero(pv <= .05 * np.arange(1, len(pv) + 1) / len(pv))[0]
    return int(i.max() + 1) if len(i) else 0
from math import erfc
zsc = (med.loc[A_ok] - nac) / ep.loc[A_ok]
ps = zsc.abs().stack().sort_values(ascending=False)
pv = np.array([erfc(z / 2**.5) for z in ps]); m = len(pv)
print("comparações curso x área:", m, "| fora da média a 5% sem correção", int((pv < .05).sum()), "| após Benjamini-Hochberg", bh_n(pv))

titulo("5. INTERVALO, CURSOS PEQUENOS E FAIXAS")
o = of.loc[com]; lo, hi = wilson(o.prof, o.part); larg = (hi - lo) * 100
print("participantes: mínimo", int(o.part.min()), "| <20:", int((o.part < 20).sum()), "| <30:", int((o.part < 30).sum()), "| <50:", int((o.part < 50).sum()))
for n0, n1 in ((0, 30), (30, 50), (50, 100), (100, 999)):
    s = (o.part >= n0) & (o.part < n1); print(f"  {n0}-{n1 - 1} participantes: {s.sum()} cursos, largura mediana do IC95 {larg[s].median():.1f} pp")
faixa = lambda x: np.digitize(x, [.40, .60, .75, .90])
print("cursos cujo IC95 cruza mais de uma faixa:", int((faixa(lo) != faixa(hi)).sum()), "de", len(o))
pr = o.prof / o.part; mu = o.prof.sum() / o.part.sum()
# beta-binomial por momentos
N, K = o.part.sum(), len(o)
s2 = (o.part * (pr - mu)**2).sum(); nb = N - (o.part**2).sum() / N
rho = (s2 - (K - 1) * mu * (1 - mu)) / (mu * (1 - mu) * (nb - (K - 1))); forca = 1 / rho - 1
enc = (o.prof + mu * forca) / (o.part + forca)
print(f"encolhimento: média {mu:.3f}, rho {rho:.3f}, peso equivalente a {forca:.1f} alunos; mudança máxima {(enc - pr).abs().max() * 100:.1f} pp")

titulo("5b. COMPARAÇÃO JUSTA (2025: perfil só de concluintes)")
def perfil(ano):
    def f(n, col, bons, fora=()):
        q = le(ano, n); s = q[col].where(~q[col].isin(fora))
        return s.isin(bons).where(s.notna()).astype(float).groupby(q.CO_CURSO).agg(["mean", "count", "size"])
    r9 = f(15, "QE_I09", ["F", "G"]); m6 = f(12, "QE_I06", ["E", "F", "G"], ["H"]); af = f(17, "QE_I11", list("BCDEF"))
    i = le(ano, 6); idade = num(i.NU_IDADE).groupby(i.CO_CURSO).mean()
    return pd.DataFrame({"renda>10SM": r9["mean"], "mãe superior": m6["mean"], "ação afirmativa": af["mean"], "idade": idade,
                         "cobertura": r9["count"] / r9["size"]})
P5, P6 = perfil("2025"), perfil("2026")
y5 = v5.groupby("CO_CURSO").nt.agg(n="size", k=lambda s: (s >= 60).sum())
q = P5.join(y5).query("n>=20 and cobertura>=.8").copy(); q["y"] = q.k / q.n
X0 = ["renda>10SM", "mãe superior", "ação afirmativa", "idade"]
print("cursos", len(q), "| correlação com % proficiente:", q[X0 + ["y"]].corr().y[X0].round(2).to_dict())
def ajusta(M):
    M = np.column_stack([np.ones(len(M)), (M - M.mean(0)) / M.std(0)]); w = q.n.to_numpy(float); y = q.y.to_numpy()
    H = M @ np.linalg.solve(M.T @ (M * w[:, None]), (M * w[:, None]).T)
    e = (y - H @ y) / (1 - np.diag(H)); med_ = (y * w).sum() / w.sum()       # resíduo deixando o curso de fora
    return y - e, e, 1 - (w * e**2).sum() / (w * (y - med_)**2).sum()
prev, res, r2 = ajusta(q[X0].to_numpy(float))
adm = le("2025", 1).drop_duplicates("CO_CURSO").set_index("CO_CURSO").CO_CATEGAD
pub = adm.reindex(q.index).isin(["1", "2", "3"]).astype(float).to_numpy()[:, None]
_, _, r2p = ajusta(np.hstack([q[X0].to_numpy(float), pub]))
v = prev.clip(.02, .98); var_b = v * (1 - v) / q.n
tau2 = max(0, ((res**2 - var_b) * q.n).sum() / q.n.sum()); z = res / np.sqrt(tau2 + var_b)
print(f"R² fora da amostra: perfil {r2:.3f}; perfil + pública/privada {r2p:.3f} | desvio entre cursos não explicado {np.sqrt(tau2) * 100:.1f} pp")
print("fora do intervalo de previsão de 95%: acima", int((z > Z).sum()), "abaixo", int((z < -Z).sum()), "de", len(q),
      "| esperado só por acaso ~", round(.05 * len(q)), "| após Benjamini-Hochberg", bh_n([erfc(abs(k) / 2**.5) for k in z]))
print("erro absoluto mediano (pp):", round(np.median(np.abs(res)) * 100, 1))
com2 = P5.index.intersection(P6.index).intersection(com)
print("2026: perfil mistura 4º ano; no curso mediano o 4º ano é", round((tp.n3 / (tp.n1 + tp.n3)).loc[com].median(), 2), "das linhas")
print("idade média 2025 x 2026 (mesmos cursos):", P5.idade[com2].mean().round(1), P6.idade[com2].mean().round(1))
