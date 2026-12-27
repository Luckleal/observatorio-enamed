"""Mede o assistente. Os valores esperados de perguntas.json saíram das planilhas brutas do Inep e da lista oficial do Enare, não das consultas.
Sem custo (padrão): confere as consultas e as travas com uma IA simulada.
Com --api: faz as perguntas à Claude de verdade e mede os acertos. Tem custo; precisa da variável ANTHROPIC_API_KEY."""
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace as N

raiz = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(raiz / "painel"))
import assistente as a
import consultas as q

if not q.TEM_ENARE:
    sys.exit("Este teste precisa dos arquivos do Enare em painel/dados, que não vão no repositório. Veja o README.")
P = json.loads((raiz / "scripts/perguntas.json").read_text(encoding="utf-8"))
for p in P:          # o teste cita o hospital pelo nome; o número muda quando a lista muda
    if p["consulta"] == "nota_da_residencia" and p["opcoes"]["co_hospital"]:
        p["opcoes"]["co_hospital"] = int(q.HOSPITAIS.index[q.HOSPITAIS.hospital_local == p["opcoes"]["co_hospital"]][0])
erros = []


def ok(nome, certo, detalhe=""):
    print("OK  " if certo else "ERRO", nome, "" if certo else detalhe)
    if not certo:
        erros.append(nome)


def com_api():
    import anthropic
    cliente = anthropic.Anthropic(timeout=60)

    def uma(p):
        try:
            r = a.perguntar(cliente, p["pergunta"])
        except a.Falha as e:
            return p, None, [str(e)]
        f = []
        if p["consulta"]:
            iguais = [c for c in r["consultas"] if c[0] == p["consulta"] and all(c[1].get(k) == v or (k == "especialidade" and q.sem_acento(c[1].get(k)) == q.sem_acento(v)) for k, v in p["opcoes"].items())]
            f += [] if iguais else [f"consulta diferente: {r['consultas']}"]
        elif any(c[0] in ("resultado_enamed", "nota_da_residencia", "resumo_grupo") for c in r["consultas"]):
            f.append("consultou dados fora do tema")
        f += [f"faltou “{t}”" for t in p["contem"] if q.sem_acento(t) not in q.sem_acento(r["texto"])]
        f += ["texto trocado por número sem origem"] if r["trocado"] else []
        return p, r, f
    with ThreadPoolExecutor(4) as e:
        res = list(e.map(uma, P))
    for p, r, f in res:
        ok(p["pergunta"], not f, f"{f} | {r['texto'] if r else ''}")
    tk = [sum(r["tokens"][i] for _, r, _ in res if r) for i in (0, 1)]
    print(f"{len(P) - len(erros)} de {len(P)} certas; tokens de entrada {tk[0]}, de saída {tk[1]}")


def simulada(*passos):
    """Imita a API: devolve os passos na ordem e guarda o que recebeu."""
    fila, visto = list(passos), []

    def create(**k):
        visto.append(json.loads(json.dumps(k["messages"], default=lambda o: getattr(o, "__dict__", str(o)))))
        conteudo, parada = fila.pop(0)
        return N(content=conteudo, stop_reason=parada, usage=N(input_tokens=1, output_tokens=1, cache_read_input_tokens=None, cache_creation_input_tokens=0))
    return N(beta=N(messages=N(create=create)), visto=visto)


def usa(nome, **k):
    return [N(type="tool_use", id="t1", name=nome, input=k)], "tool_use"


def diz(t, parada="end_turn"):
    return [N(type="text", text=t)], parada


def falha(cliente):
    try:
        a.perguntar(cliente, "x")
    except a.Falha as e:
        return str(e)


def sem_api():
    for p in P:
        if p["consulta"]:
            t = json.dumps(q.executar(p["consulta"], p["opcoes"]), ensure_ascii=False)
            faltam = [x for x in p["na_consulta"] if x not in t]
            ok("consulta: " + p["pergunta"], not faltam, f"{faltam} em {t[:300]}")
    # Busca: (texto, trechos que precisam aparecer, trechos que não podem)
    for texto, tem, nao in (("São Paulo", ["USP), São Paulo", "UNIFESP"], ["Paulo Afonso"]), ("PUC-SP", ["Sorocaba"], ["Campinas"]), ("Estácio de Sá", ["código 18594", "código 5001183"], []), ("puc", ["PUC-CAMPINAS", "PUCPR"], []), ("USP Ribeirão", ["USP), Ribeirão Preto"], ["Bauru"]), ("ufam coari", ["Coari"], ["Manaus"]), ("zzzz", [], ["/"])):
        nomes = " | ".join(l["faculdade"] for l in q.executar("buscar_faculdade", {"texto": texto})["tabela"])
        ok(f"busca “{texto}”", all(x in nomes for x in tem) and not any(x in nomes for x in nao), nomes)
    # Zero nunca aparece como nota
    ok("nenhuma nota zero", not (q.RESIDENCIA.nota_corte == 0).any())
    sem = q.RESIDENCIA[q.RESIDENCIA.nota_corte.isna()].iloc[0]
    t = q.executar("nota_da_residencia", {"co_hospital": int(q.HOSPITAIS.index[q.HOSPITAIS.hospital_local == sem.hospital_local][0]), "especialidade": sem.especialidade})
    ok("nota ausente vem com o motivo", sem.situacao.lower() in json.dumps(t, ensure_ascii=False).lower())
    for texto, tem, nao in (("Hospital Geral de Fortaleza", ["Hospital Geral de Fortaleza"], ["César Cals"]), ("UFMG", ["HC/UFMG"], ["Manaus"]), ("hospital universitario piaui", ["Teresina"], ["Dourados"]), ("Einstein", [], ["/"]), ("UFTM", ["Uberaba"], ["Araguaína"]), ("INCA", ["Instituto Nacional de"], []), ("HGF", ["Hospital Geral de Fortaleza"], []), ("UnB", ["Brasília"], [])):
        nomes = " | ".join(l["nome"] for l in q.executar("buscar_hospital", {"texto": texto})["tabela"])
        ok(f"busca hospital “{texto}”", all(x in nomes for x in tem) and not any(x in nomes for x in nao), nomes)
    HC = int(q.HOSPITAIS.index[q.HOSPITAIS.hospital_local.str.startswith("Hospital das Clínicas da UFMG")][0])
    t = q.executar("nota_da_residencia", {"especialidade": "cardio", "uf": "CE"})
    ok("“cardio” acha Cardiologia", any(l["especialidade"] == "Cardiologia" for l in t["tabela"]), t["resposta"])
    fb = q.HOSPITAIS.index[q.HOSPITAIS.hospital_local == "Universidade Federal da Bahia, Salvador/BA"][0]
    t = q.executar("nota_da_residencia", {"co_hospital": int(fb), "especialidade": "Clínica Médica"})
    ok("último convocado da UFBA em Clínica Médica", "Nota do último convocado da lista de espera: 750" in t["resposta"] and "contando cotas: 21." in t["resposta"] and "nota de corte 860" in t["resposta"], t["resposta"])
    t = q.executar("nota_da_residencia", {"co_hospital": HC, "especialidade": "Dermatologia"})
    ok("sem nota do último, não informa os convocados", "Sem nota do último" in t["resposta"] and t["tabela"][0]["convocados da lista de espera"] == "não informado", t["resposta"])
    ruins = [h for h in q.HOSPITAIS.index for t in [q.executar("nota_da_residencia", {"co_hospital": int(h)})] if "nan" in json.dumps(t, ensure_ascii=False).split() or not t["resposta"]]
    ok("todos os hospitais respondem", not ruins, ruins[:3])
    # Travas
    for nome, k in (("apagar", {}), ("resultado_enamed", {"co_curso": "389"}), ("resultado_enamed", {"co_curso": 1, "ano": 2026}), ("resultado_enamed", {"co_curso": 389, "ano": 2023}),
                    ("resultado_enamed", {}), ("explicar", {"tema": "x"}), ("resumo_grupo", {"uf": "XX", "ano": 2026}), ("nota_da_residencia", {"co_hospital": 1, "sql": "drop"}), ("nota_da_residencia", {}), ("nota_da_residencia", {"co_hospital": 9999}), ("nota_da_residencia", {"co_hospital": HC, "uf": "SP"}), ("nota_da_residencia", {"especialidade": "Astrologia"})):
        try:
            q.executar(nome, k); certo = False
        except q.Pedido:
            certo = True
        ok(f"recusa {nome} {k}", certo)
    c = usa("resultado_enamed", co_curso=389, ano=2026)
    r = a.perguntar(simulada(c, diz("A UFAM teve conceito 3, com 67 de 99 proficientes (67,7%).")), "UFAM?")
    ok("texto fiel é mantido", not r["trocado"] and r["texto"].startswith("A UFAM"))
    r = a.perguntar(simulada(c, diz("A UFAM teve 81,2% de proficientes.")), "UFAM?")
    ok("número inventado é trocado pelo da consulta", r["trocado"] and "67 de 99" in r["texto"])
    r = a.perguntar(simulada(diz("A nota é 799,99.")), "Einstein?")
    ok("número sem consulta é barrado", r["trocado"] and "799" not in r["texto"])
    for nome, perg, hist, passos in (
            ("número da pergunta contra resultado suspenso", "No curso 49060, 70 de 120 (58%) foram proficientes em 2025?", (), (usa("resultado_enamed", co_curso=49060, ano=2025), diz("Sim: 70 de 120 foram proficientes, ou 58%."))),
            ("número da pergunta como nota de corte", "Fiz 790. E o HC da UFMG?", (), (usa("nota_da_residencia", co_hospital=HC, especialidade="Dermatologia"), diz("A nota de corte foi 790."))),
            ("número do histórico", "E agora?", (("A UFMG teve 95%?", "Teve 95%."),), (diz("A UFMG teve 95%."),)),
            ("número por extenso", "UFAM?", (), (c, diz("A UFAM teve noventa por cento de proficientes."))),
            ("dia do aviso como quantidade", "UFBA?", (), (usa("nota_da_residencia", co_hospital=int(fb), especialidade="Clínica Médica"), diz("Foram 31 convocados."))),
            ("ordinal do aviso como quantidade", "UFBA?", (), (usa("nota_da_residencia", co_hospital=int(fb), especialidade="Clínica Médica"), diz("Foram 3 convocados."))),
            ("código do curso como quantidade", "UFAM?", (), (usa("buscar_faculdade", texto="UFAM Manaus"), diz("A UFAM teve 389 proficientes.")))):
        r = a.perguntar(simulada(*passos), perg, hist)
        ok("barra " + nome, r["trocado"], r["texto"])
    r = a.perguntar(simulada(usa("nota_da_residencia", co_hospital=int(fb), especialidade="Clínica Médica"), diz("Depois da 3ª oportunidade o corte foi 860; o último convocado até 31/03/2026 teve 750.")), "UFBA?")
    ok("data e ordinal do aviso são aceitos", not r["trocado"], r["texto"])
    cl = simulada(usa("resultado_enamed", co_curso=1, ano=2026), diz("Não achei esse curso."))
    r = a.perguntar(cl, "x"); volta = cl.visto[1][-1]["content"][0]
    ok("erro da consulta volta para a IA", volta["is_error"] and "fora do projeto" in volta["content"])
    ct = a.consultas.nota_da_residencia(None, "Cirurgia Torácica", None)
    an = a.consultas.nota_da_residencia(None, "Anestesiologia", "RJ")
    ot = a.consultas.nota_da_residencia(None, "Otorrinolaringologia", None)
    ok("trava: número de etiqueta não vale como quantidade", all(a.conferir(q, [x]) for q, x in (("São 10 vagas no hospital.", a.consultas.nota_da_residencia(None, "Cirurgia Torácica", "TO")), ("Há 2023 programas.", ct))))
    ok("trava: etiqueta citada como na fonte passa", not a.conferir("O bônus é de 10% a mais; no CBR, SBA: 4º quartil; SBCT: Prata B2.", [an, ct]), a.conferir("O bônus é de 10% a mais; no CBR, SBA: 4º quartil; SBCT: Prata B2.", [an, ct]))
    ok("trava: 10% e 2023 em outras frases certas", not any(a.conferir(q, [an, ct, ot]) for q in ("A nota tem 10% de bônus.", "Há acréscimo de 10% na nota.", "A ABORL-CCF avaliou em 2023.")))
    ok("trava: 10% e 2023 como quantidade", all(a.conferir(q, [ot]) for q in ("O hospital tem 10% a mais de vagas.", "A ABORL-CCF tem 2023 programas.")))
    ok("bônus: nota sem o asterisco é barrada", a.conferir("O corte foi 836,00.", [an]) and a.conferir("O corte foi 836.", [an]) and not a.conferir("O corte foi 836,00*.", [an]))
    comum = next(n for n, s in a.NOTA.findall(json.dumps(an["tabela"], ensure_ascii=False)) if not s and float(n.replace(",", ".")) >= 500 and n + "*" not in str(an))
    ok("bônus: asterisco inventado é barrado", a.conferir(f"O corte foi {comum}*.", [an]) and not a.conferir(f"O corte foi {comum}.", [an]), comum)
    ok("bônus: negrito não vira asterisco", (a.limpar("Foi **902,00***."), a.limpar("Foi **650,00**."), a.limpar("Foi 902,00\\*.")) == ("Foi 902,00*.", "Foi 650,00.", "Foi 902,00*."))
    ok("recusa vira aviso", "não pode responder" in (falha(simulada(diz("", "refusal"))) or ""))
    ok("resposta cortada vira aviso", "completa" in (falha(simulada(diz("A UF", "max_tokens"))) or ""))
    ok("consultas sem fim param", "demais" in (falha(simulada(*[c] * a.MAX_PASSOS)) or ""))
    ok("números em formato brasileiro", a.numeros("6.752 vagas, 793,85 e 67,7%") == {6752.0, 793.85, 67.7})
    print(len(erros), "erro(s)")


com_api() if "--api" in sys.argv else sem_api()
sys.exit(bool(erros))
