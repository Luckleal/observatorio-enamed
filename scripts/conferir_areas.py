import sys, pathlib, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
r=pathlib.Path(sys.argv[1])
f=next(p for p in (r/"2026/extraido").rglob("*.txt") if p.name.lower()=="microdados_enade_2026_arq3.txt")
d=pd.read_csv(f,sep=";",encoding="utf-8-sig",dtype=str,na_values=[".",""," "])
A=[f"QT_ACERTO_AREA_{i}" for i in range(1,8)]
d[A]=d[A].apply(pd.to_numeric)
d["fim"]=pd.to_numeric(d.NU_ANO_CURSO)*10+pd.to_numeric(d.IN_SEMESTRE_CURSO)
v=d[d.TP_PRES=="555"].copy()
v["certos"]=v.DS_VT_ACE_OBJ.str.count("1"); v["soma"]=v[A].sum(axis=1)
for k,g in v.groupby("IN_REAPLICACAO"):
    print("reaplicação",k,"n",len(g),"itens",g.NU_ITEM.unique(),"máximos",g[A].max().tolist(),"soma dos máximos",g[A].max().sum(),"soma=acertos do vetor",round((g.soma==g.certos).mean(),4))
    print("  alunos no máximo por área",[(g[a]==g[a].max()).sum() for a in A])
x=v[(v.fim<=20271)&(v.IN_REAPLICACAO=="0")]
for nome,den in (("antigo",[16,16,14,16,15,10,10]),("agente",[16,15,14,16,13,10,10])):
    print(nome,[round(x[a].mean()/n*100,1) for a,n in zip(A,den)])
