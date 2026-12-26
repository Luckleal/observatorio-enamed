"""Gera os CSV do Power BI a partir dos agregados do painel. Uso: exportar_powerbi.py (na raiz do projeto)"""
import pandas as pd
a = pd.read_parquet("painel/dados/areas.parquet").rename(columns={"n": "qt_provas"})
for col in ("pc", "pc_brasil", "ic_inf", "ic_sup"):
    a[col] = (a[col] / 100).round(6)
a = a[["co_curso", "nr_area", "no_area", "qt_provas", "pc", "pc_brasil", "ic_inf", "ic_sup", "leitura", "nivel_area"]]
a.to_csv("powerbi/dados/areas_2026.csv", index=False, encoding="utf-8")
print(len(a))
