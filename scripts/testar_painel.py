"""Abre a tela Brasil com filtros e as telas de curso e área para um curso de cada situação.
Uso, na raiz: uv run --no-project --with-requirements painel/requirements.txt python scripts/testar_painel.py"""
import json, logging, os, pathlib, subprocess, sys
import pandas as pd
from streamlit.testing.v1 import AppTest

logging.disable(logging.WARNING)
raiz = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(raiz / "painel"))
os.environ.pop("ANTHROPIC_API_KEY", None)      # os testes nunca chamam a API
fonte = (raiz / "painel/app.py").read_text(encoding="utf-8").replace("__file__", repr(str(raiz / "painel/app.py")))
corpo = fonte[:fonte.index("P_AREAS = st.Page")] + "P_AREAS = None\n"
c = pd.read_parquet(raiz / "painel/dados/cursos.parquet")
tem25 = set(c[(c.nu_ano == 2025) & c.pc_proficientes.notna()].co_curso)
c = c[c.nu_ano == 2026].copy()
c["peq"], c["t25"] = c.qt_participantes.astype(float) < 30, c.co_curso.isin(tem25)
am = c.groupby(["nivel_area", "co_conceito", "peq", "t25"], dropna=False).head(1)

def abrir(pagina, curso=None, uf=None):
    at = AppTest.from_string(corpo + f"pagina_{pagina}()\n", default_timeout=40)
    if curso: at.query_params["curso"] = str(curso)
    at.run()
    if uf: at.selectbox(key="f_uf").set_value(uf).run()
    return (pagina, curso or uf, at.exception[0].message[:300] if at.exception else None,
            [x.value for x in list(at.subheader) + list(at.info) + list(at.warning)][:3])

def mexer(pagina, *passos):
    at = AppTest.from_string(corpo + f"pagina_{pagina}()\n", default_timeout=40).run()
    for tipo, chave, valor in passos: getattr(at, tipo)(key=chave).set_value(valor).run()
    return (pagina, passos[-1], at.exception[0].message[:300] if at.exception else None, [x.value for x in list(at.info) + list(at.warning) + list(at.markdown)][-2:])

ENARE = (raiz / "painel/dados/hospitais_enare.parquet").exists()      # fora do repositório: sem ele, as telas de residência ficam ocultas
SOC = (raiz / "painel/dados/classificacao_sociedades.parquet").exists()
PARTES = 4          # processos separados: o Streamlit não aceita dividir em threads
def rodar(x): return (abrir if x[0] == "abrir" else mexer)(*x[1:])

def main():
    r = [("abrir", "brasil", None, u) for u in (None, "AP", "SC", "SP")] + [("abrir", p) for p in ("metodo", "perguntas") + ("hospitais", "residencia") * ENARE]
    if ENARE:
        um = pd.read_parquet(raiz / "painel/dados/hospitais_enare.parquet").groupby("edicoes").hospital_local.first()      # um hospital de cada situação
        r += [("mexer", "hospitais", ("selectbox", "h_hosp_Todos_Todas_Todas", h)) for h in um]
        r += [("mexer", "hospitais", ("selectbox", "h_esp", "Neurorradiologia"), ("selectbox", "h_hosp_Todos_Todas_Neurorradiologia", "Hospital Geral de Fortaleza, Fortaleza/CE"))]
        r += [("mexer", "hospitais", ("selectbox", "h_uf", "CE"), ("selectbox", "h_cid_CE", "Fortaleza/CE"), ("selectbox", "h_esp", "Pediatria")),
              ("mexer", "hospitais", ("selectbox", "h_uf", "AC"), ("selectbox", "h_esp", "Dermatologia")) if "AC" in set(pd.read_parquet(raiz / "painel/dados/hospitais_enare.parquet").sg_uf) else ("abrir", "hospitais"),
              ("mexer", "residencia", ("selectbox", "r_uf", "CE"), ("selectbox", "r_cid_CE", "Sobral/CE"))]
        r += [("mexer", "residencia", ("selectbox", "r_esp", "Dermatologia")), ("mexer", "residencia", ("selectbox", "r_tipo", "Ano adicional"), ("selectbox", "r_uf", "SP")),
              ("mexer", "residencia", ("selectbox", "r_esp", "Dermatologia"), ("selectbox", "r_tipo", "Ano adicional"))]
    if SOC:
        r += [("abrir", "sociedades"), ("mexer", "sociedades", ("selectbox", "s_esp", "Radiologia e Diagnóstico por Imagem"), ("selectbox", "s_soc_Radiologia e Diagnóstico por Imagem", "CBR"), ("selectbox", "s_tipo", "Com nota ou nível"), ("selectbox", "s_uf", "BA")),
              ("mexer", "sociedades", ("selectbox", "s_uf", "Não informado")), ("mexer", "sociedades", ("text_input", "s_busca", "sao rafael")), ("mexer", "sociedades", ("text_input", "s_busca", "xyzxyz"))]
    r += [("mexer", "perguntas", ("radio", "p_tipo", t), ("selectbox", "p_curso", k)) for t in ("Nota no Enamed", "Acertos por área") for k in (389, 1107)]
    if ENARE: r += [("mexer", "perguntas", ("radio", "p_tipo", "Notas da residência"), ("selectbox", "p_hosp", 1))]
    r += [("mexer", "perguntas", ("radio", "p_tipo", "Resumo do Brasil"))]
    r += [("abrir", p, int(k)) for k in am.co_curso for p in ("curso", "areas")]
    if len(sys.argv) > 1: return print("PARTE" + json.dumps([rodar(x) for x in r[int(sys.argv[1])::PARTES]], default=str))
    filhos = [subprocess.Popen([sys.executable, __file__, str(i)], stdout=subprocess.PIPE, text=True, encoding="utf-8") for i in range(PARTES)]
    saidas = [f.communicate()[0] for f in filhos]; total = len(r)
    assert all(f.returncode == 0 for f in filhos), "uma parte do teste não terminou"
    partes = [json.loads(next(l for l in s.splitlines() if l.startswith("PARTE"))[5:]) for s in saidas]
    r = [partes[i % PARTES][i // PARTES] for i in range(total)]
    ruins = [x for x in r if x[2]]
    for x in r[5:26]: print(x[0], x[1], x[3])
    print(len(r), "telas abertas;", len(ruins), "com erro", ruins[:3]); sys.exit(bool(ruins))

if __name__ == "__main__": main()
