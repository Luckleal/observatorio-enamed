import sys, pathlib, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
r=pathlib.Path(sys.argv[1])
def le(y,n):
    f=next(p for p in (r/y/"extraido").rglob("*.txt") if p.name.lower()==f"microdados_enade_{y}_arq{n}.txt")
    return pd.read_csv(f,sep=";",encoding="utf-8-sig",dtype=str,na_values=[".",""," "])
num=lambda s: pd.to_numeric(s.str.replace(",","."),errors="coerce")
c=pd.read_excel(r/"conceito/conceito_enamed_2026.xlsx",dtype={"Código do Curso":str})
c=c[c["Código do Curso"].notna()&c["Nome da IES¹"].notna()].set_index("Código do Curso")
of=c.iloc[:,[13,14,15]].copy(); of.columns=["insc","part","prof"]; of=of.apply(pd.to_numeric,errors="coerce")
d=le("2026",3); d["nt"]=num(d.NT_GER); d["fim"]=num(d.NU_ANO_CURSO)*10+num(d.IN_SEMESTRE_CURSO)
print(d.fim.value_counts().sort_index().to_dict())
for corte in (20262,20271,20272):
    x=d[d.fim<=corte]; f=lambda y: y.groupby("CO_CURSO").size().reindex(of.index,fill_value=0)
    n,p,q=f(x),f(x[x.TP_PRES=="555"]),f(x[x.nt>=60])
    print(corte,"linhas",len(x),"inscritos ok",(n==of.insc).sum(),"particip. ok",(p==of.part).sum(),"proficientes ok",(q==of.prof).sum(),"| com nota",x.nt.notna().sum(),"prof",(x.nt>=60).sum(),"dif. abs. inscritos",(n-of.insc).abs().sum(),"prof",(q-of.prof).abs().sum())
    if corte==20271:
        A=[k for k in d if k.startswith("QT_ACERTO")]; M=[16,15,14,16,13,10,10]
        z=x[(x.TP_PRES=="555")&(x.IN_REAPLICACAO=="0")]
        for k,m in zip(A,M): 
            v=num(z[k])/m*100; g=v.groupby(z.CO_CURSO).mean()[of.part[of.part>=20].index.intersection(z.CO_CURSO.unique())]
            print(k,"média %",round(v.mean(),1),"cursos p10/p90",g.quantile([.1,.9]).round(1).tolist())
print("nacional oficial",round(of.prof.sum()/of.part.sum(),4),"cursos com <20 participantes",(of.part<20).sum())
d5=le("2025",3); n5=num(d5.NT_GER).dropna(); print("2025 com nota",len(n5),"prof>=60",(n5>=60).sum(),"exato 60.0",(n5==60).sum())
