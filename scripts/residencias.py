"""Prepara os programas de residência médica com bolsa do Ministério da Saúde (SIG-Residências 2026) para o Power BI.
Gera powerbi/dados/residencias_2026.csv. NÃO são todas as residências do país: só as que têm bolsa federal.
As colunas de sexo e raça/cor ficam de fora de propósito: há programas com um único residente."""
import csv, io, pathlib, sqlite3, tempfile, zipfile
RAIZ = pathlib.Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory() as t:
    with zipfile.ZipFile(RAIZ/"dados/brutos/ibge/Localidades_Brasil_2022_gpkg.zip") as z:
        g = z.extract(next(n for n in z.namelist() if n.endswith(".gpkg")), t)
    c = sqlite3.connect(g)
    mun = {str(k)[:6]: (n, u) for k, n, u in c.execute("select distinct CD_MUN, NM_MUN, SIGLA_UF from BR_localidades_2022")}
    c.close()
with zipfile.ZipFile(RAIZ/"dados/brutos/residencia/pro-residencias-prm_2026_csv.zip") as z:
    linhas = list(csv.DictReader(io.StringIO(z.read(z.namelist()[0]).decode("utf-8-sig")), delimiter=";"))
saida = []
for l in linhas:
    nome, uf = mun[l["co_ibge"]]; assert uf == l["sg_uf"], l
    inst = " ".join((l["no_fantasia"].strip() or l["no_razao_social"]).replace("*", " ").split())
    bolsas = float(l["bolsas_financiadas"].replace(",", ".")); assert bolsas == int(bolsas)
    saida.append((l["nu_cnpj"], inst, nome, uf, l["tipo_programa"], l["programa"], int(l["duracao"]), int(bolsas)))
with open(RAIZ/"powerbi/dados/residencias_2026.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(("nu_cnpj", "no_instituicao", "no_municipio", "sg_uf", "tp_programa", "no_programa", "qt_anos", "qt_residentes")); w.writerows(sorted(saida))
print("programas", len(saida), "| CNPJ", len({s[0] for s in saida}), "| cidades", len({s[2:4] for s in saida}), "| UF", len({s[3] for s in saida}), "| residentes", sum(s[7] for s in saida))
print("linhas repetidas por CNPJ+programa+tipo:", len(saida) - len({(s[0], s[2], s[4], s[5]) for s in saida}), "| sem residente:", sum(s[7] == 0 for s in saida), "| sem nome:", sum(not s[1] for s in saida), "| maior nome:", max(len(s[1]) for s in saida))
