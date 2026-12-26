import sys, pathlib, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
r=pathlib.Path(sys.argv[1])
def le(y,n):
    f=next(p for p in (r/y/"extraido").rglob("*.txt") if p.name.lower()==f"microdados_enade_{y}_arq{n}.txt")
    return pd.read_csv(f,sep=";",encoding="utf-8-sig",dtype=str,na_values=[".",""," "])
num=lambda s: pd.to_numeric(s.str.replace(",","."),errors="coerce")
for y in ("2025","2026"):
    a,g,d=le(y,1),le(y,2),le(y,3)
    print("\n##",y,"inscrição",a.TP_INSCRICAO.value_counts(dropna=False).to_dict(),"cursos",a.CO_CURSO.nunique(),"IES",a.CO_IES.nunique())
    print("presença",d.TP_PRES.value_counts(dropna=False).to_dict())
    print("proficiencia valores",d.PROFICIENCIA.value_counts(dropna=False).head(6).to_dict())
    cols=["NT_GER"]+[c for c in d if c.startswith("QT_ACERTO")]
    d[cols]=d[cols].apply(num); print(d[cols].describe().round(2).to_string())
    print("mesma ordem de cursos arq1xarq3:",(a.CO_CURSO.values==d.CO_CURSO.values).all())
    q=le(y,4); print("questionário respondido",round(q.QE_I18.notna().mean(),3))
    print("renda familiar QE_I09",le(y,15).QE_I09.value_counts(dropna=False).to_dict())
    if y=="2026":
        c=pd.read_excel(r/"conceito/conceito_enamed_2026.xlsx",dtype={"Código do Curso":str})
        c=c[c["Código do Curso"].notna()&c["Nome da IES¹"].notna()]
        print("planilha",c.shape,c["Conceito Enade (Faixa)"].value_counts(dropna=False).to_dict())
        print("inscritos",c.iloc[:,14].sum(),"participantes",c.iloc[:,15].sum(),"proficientes",c.iloc[:,16].sum(),"duplicados",c["Código do Curso"].duplicated().sum(),"cursos em comum",len(set(c["Código do Curso"])&set(d.CO_CURSO)))
        for tp in sorted(d.PROFICIENCIA.dropna().unique())[:5]:
            t=d[d.PROFICIENCIA==tp]; print("PROF",tp,len(t),t.NT_GER.min(),t.NT_GER.max())
