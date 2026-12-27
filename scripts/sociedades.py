"""Junta o que cada sociedade médica publica sobre os serviços de formação e liga as 4 com nota ou nível aos programas do Enare.

Entrada: dados/brutos/sociedades/grupo_{a,b,c}.csv (cópia do que cada site mostrava em 26/12/2026; as fontes estão nos .md ao lado).
Rode por último: notas_residencia.py, convocados_reserva.py, ultimo_convocado.py e então este.
As escalas não se comparam entre sociedades. Quem não aparece não foi mal avaliado: pode só não ter se inscrito.
A ligação está em ligacao_enare.csv, escrita à mão por nome e cidade. Na dúvida, fica vazia; sem letra na ABORL-CCF, também.
As listas e a ligação não vão ao GitHub: a licença não foi confirmada."""
import datetime, pathlib, re, sqlite3, sys, tempfile, zipfile
import pandas as pd
RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
from notas_residencia import chave
CONSULTA = datetime.date(2026, 12, 26)
GRAFIA = {"UBERABAMG": "UBERABA", "S J RIO PRETO": "SÃO JOSÉ DO RIO PRETO", "MOJI-MIRIM": "MOGI MIRIM"}      # erros de digitação da fonte
NOTA, CRED, PROV, LISTA = "Com nota ou nível", "Credenciado, sem nota", "Provisório ou em avaliação", "Só lista, sem avaliação"
NEGADO = "Avaliado, não reconhecido"
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
TIPOS = {"classificação graduada": NOTA, "credenciado ou não": CRED, "credenciado, com prazo de reavaliação": CRED, "temporário": PROV, "lista informativa (sem avaliação da sociedade)": LISTA}
TEM, SO, INF, NADA, BLOQ, FORA = "Publica nota ou nível", "Só diz quem é credenciado", "Só tem lista informativa", "Não achamos lista", "Site não abriu para leitura automática", "Não usada: os termos do site proíbem"
# sigla | especialidade | o que publica | como ler | endereço
SOCIEDADES = [l.split(" | ") for l in f"""
CBR | Radiologia e Diagnóstico por Imagem; Ultrassonografia | {TEM} | A, B, C e D são grupos pela média dos residentes nas provas do CBR de 2022 a 2024. Mede a prova, não a estrutura. Só entra quem tem cadastro e pelo menos 5 participantes. O mapa do site também lista os credenciados. | https://cbr.org.br/cbr-formacao/credenciamentos/
SBA | Anestesiologia; Dor; Medicina paliativa | {TEM} | O 4º quartil é o mais alto e o 1º é o mais baixo. É a posição do centro em relação aos outros no relatório de 2025. "Não elegível" não é reprovação: o centro ainda não completou um ciclo de 3 anos de treinamento. Dor e paliativa só têm credenciamento. | https://apps.sbahq.org/ranking/
SBCT | Cirurgia Torácica | {TEM} | Ouro (A1, A2), Prata (B1 a B3) ou Bronze (C1), pela pontuação do formulário e por visita. A página não tem data. | https://www.sbct.com.br/credenciamento-dos-servicos-ct/
ABORL-CCF | Otorrinolaringologia | {TEM} | Letras A, B+, B, C+, C e D. O arquivo não explica cada letra; entendemos que A é a mais alta. O arquivo é de novembro de 2023: é antigo e pode ter mudado. Em 22 serviços ele não separa B de B+. O mapa do site só diz quem é credenciado. | https://aborlccf.org.br/wp-content/uploads/2026/10/Avaliacao-de-Servicos.pdf
SBU | Urologia | {SO} | Pleno, condicional (com exigências a cumprir) ou provisório. É situação, não nota. Olhe a validade: parte já venceu. | https://portaldaurologia.org.br/educacao-continuada/programa-de-residencia
SBOT | Ortopedia e Traumatologia | {SO} | Lista de novembro de 2026. A sociedade prepara uma escala, que só sai depois de agosto de 2027. | https://sbot.org.br/
SBN (Neurocirurgia) | Neurocirurgia | {SO} | Lista de serviços credenciados. | https://www.portalsbn.org/servicos-credenciados
SBCP (Cirurgia Plástica) | Cirurgia Plástica | {SO} | Lista de serviços credenciados. | https://servicos.cirurgiaplastica.org.br/
SBCP (Coloproctologia) | Coloproctologia | {SO} | Credenciados pela sociedade ou também pelo MEC, 2025-2026. | https://sbcp.org.br/medico/relacao-de-servicos-credenciados-na-sbcp-e-mec-2025-2026/
CBC | Cirurgia Geral | {SO} | Programa de treinamento do próprio colégio. Não é a lista de residências do MEC. | https://cbc.org.br/servicos/programa-de-treinamento-em-cirurgia/
CBCD | Cirurgia do Aparelho Digestivo | {SO} | Serviços reconhecidos pelo colégio; parte também é credenciada pelo MEC. | https://cbcd.org.br/residencia-medica/residencia-medica-reconhecida-pelo-cbcd/
CIPE | Cirurgia Pediátrica e áreas | {SO} | 11 centros de aperfeiçoamento credenciados. A lista de residências é só informativa. | https://cipe.org.br/novo/centros-de-aperfeicoamento/
SBCM (Cirurgia da Mão) | Cirurgia da Mão | {SO} | Lista de serviços credenciados. | https://www.cirurgiadamao.org.br/cet-servicos-credenciados.php
SOBED | Endoscopia Digestiva | {SO} | Centros de ensino e treinamento. | https://www.sobed.org.br/cet
SBMN | Medicina Nuclear | {SO} | Centros formadores, de residência ou aperfeiçoamento. | https://sbmn.org.br/
SBCM | Clínica médica | {SO} | São estágios credenciados, não residências. | https://www.sbcm.org.br/estagios/
SBC | Cardiologia | {SO} | 14 credenciadas com vigência e 67 com credenciamento provisório, só para 2026. | https://www.portal.cardiol.br/credenciamento
SBD | Dermatologia | {SO} | Lista de serviços credenciados. | https://sbd.org.br/profissionais/centros-de-servicos-credenciados/
SBEM | Endocrinologia | {SO} | Residências e pós-graduações credenciadas. | https://www.endocrino.org.br/servicos-credenciados/
FBG | Gastroenterologia | {SO} | Cursos de pós-graduação credenciados. | https://www.fbg.org.br/cursos-credenciados/
ABN | Neurologia | {SO} | Especializações reconhecidas. As residências aparecem no site sem dizer se são credenciadas, por isso ficaram fora. | https://abneuro.org.br/institucional/residencias-medicas-e-especializacoes/
AMIB | Medicina intensiva adulto e pediátrica | {SO} | Centros formadores credenciados. | https://amib.org.br/centros-formadores/
CBO | Oftalmologia | {SO} | Cursos credenciados para quem entrou em 2026. | https://cbo.net.br/cursos-credenciados-cbo-03-01-13
ASBAI | Alergia e imunologia | {SO} | Centros com vagas credenciadas. | https://asbai.org.br/centros-formadores-especialistas/
CMBA | Acupuntura | {SO} | Cursos chancelados pelo colégio. As residências são só lista informativa. | https://cmba.org.br/cursos-de-especializacao-chancelados-pelo-cmba/
ABCCMF | Cirurgia Crânio-Maxilo-Facial | {INF} | Centros de treinamento listados no site. | https://abccmf.org.br/medicos/?page_id=12
SBP (Patologia) | Patologia | {INF} | Lista preenchida pelo próprio serviço. | https://www.sbp.org.br/servicos-de-rm/
SBPC/ML | Patologia clínica | {INF} | Lista de residências. | https://sbpc.org.br/programa-de-residencia-medica/
SBGM | Genética médica | {INF} | Lista de residências. | https://www.sbgm.org.br/
AMHB | Homeopatia | {INF} | Lista de cursos e residências. | https://amhb.org.br/residencia-medica-4/
SBR | Reumatologia | {FORA} | A sociedade acredita serviços, mas proíbe coletar e republicar a lista. Veja no site. | https://www.reumatologia.org.br/acreditacao-de-residencia-medica/
ABP | Psiquiatria e áreas | {BLOQ} | Há uma página de programas credenciados. Abra no navegador. | https://www.abp.org.br/programas-especializacao-credenciados
AMB | Todas as especialidades | {BLOQ} | A consulta geral de serviços credenciados pede uma verificação humana. Abra no navegador. | https://amb.org.br/servicos_credenciados/
SBCCP | Cirurgia de Cabeça e Pescoço | {BLOQ} | O site recusou a leitura. | https://sbccp.org.br/
SBRT | Radioterapia | {BLOQ} | O site recusou a leitura. | https://sbradioterapia.com.br/
Febrasgo | Ginecologia e Obstetrícia e áreas | {NADA} | Só provas de título e certificação. | https://www.febrasgo.org.br/titulacoes-e-certificacao/
SBP (Pediatria) | Pediatria e áreas pediátricas | {NADA} | Só uma lista antiga de programas do MEC, que não é avaliação. | https://www.sbp.com.br/residenciamedica/programa-de-residencia/
SBMFC | Medicina de Família e Comunidade | {NADA} | Painel de programas, sem classificação. | https://sbmfc.org.br/programas-de-residencia/
SBM | Mastologia | {NADA} | Anunciou credenciamento em dezembro de 2025; a lista não foi achada. | https://sbmastologia.com.br/
SBACV | Cirurgia Vascular e áreas | {NADA} | Só explica como pedir o reconhecimento. | https://sbacv.org.br/profissionais-da-saude/programas-reconhecidos-e-credenciados-pela-sbacv/
SBCCV | Cirurgia Cardiovascular | {NADA} | Só os requisitos. | https://www.sbccv.org.br/residentes
SBCO | Cirurgia Oncológica | {NADA} | A página de residências não traz a lista. | https://sbco.org.br/residencias/
SBAIT | Cirurgia do Trauma | {NADA} | Nenhuma página de credenciamento. | https://www.sbait.org.br/educacao
SBCBM | Cirurgia Bariátrica | {NADA} | Avalia hospitais pela assistência, não pela formação. | https://sbcbm.org.br/
SBQ | Tratamento de queimaduras | {NADA} | Só divulga três residências. | https://www.sbqueimaduras.org.br/residencias-especializacoes
ABTO | Transplantes | {NADA} | Só busca de equipes de transplante. | https://site.abto.org.br/centro-de-transplantes/
SBHCI | Hemodinâmica | {NADA} | Só processos seletivos. | https://www.sbhci.org.br/centros-de-treinamento
SOBRAC | Eletrofisiologia | {NADA} | Cadastro de centros em 2026, ainda sem lista. | https://sobrac.org/
DIC | Ecocardiografia | {NADA} | Credencia centros, mas não mostra a lista. | https://www.dicsbc.org/credenciamento-para-centros-de-treinamento
SBH | Hepatologia | {NADA} | Só centros de assistência. | https://sbhepatologia.org.br/centros-de-referencia/
SBGG | Geriatria | {NADA} | A página de credenciadas está vazia. | https://sbgg.org.br/residencia-e-estagios/
ABHH | Hematologia | {NADA} | Avalia bancos de sangue, não a formação. | https://abhh.org.br
SBTMO | Transplante de medula óssea | {NADA} | Lista centros que fazem transplante, não de formação. | https://sbtmo.org.br/centros-tcth/
SBI | Infectologia | {NADA} | Lista de residências de 2021, sem avaliação. | https://infectologia.org.br/formacao/programas-de-residencia-medica/
SBN (Nefrologia) | Nefrologia | {NADA} | Nada sobre serviços de formação. | https://sbn.org.br
SBNC | Neurofisiologia Clínica | {NADA} | Lista de programas com vagas, sem avaliação. | https://sbnc.org.br/programas-de-residencia-medica-em-neurofisiologia-clinica-no-brasil/
SBOC | Oncologia Clínica | {NADA} | Nada aberto ao público. | https://sboc.org.br
SBPT | Pneumologia | {NADA} | Lista de residências e vagas, sem avaliação. | https://sbpt.org.br/portal/residencias-de-pneumologia/
ABRAMEDE | Medicina de Emergência | {NADA} | Lista de residências de 2024, sem avaliação. | https://portal.abramede.com.br/?menu=pagina&CODPAGINA=764
ANCP | Cuidados paliativos | {NADA} | Lista sem falar em credenciamento. | https://paliativo.org.br/formacao-profissional/
ABMFR | Medicina Física e Reabilitação | {NADA} | O edital de título cita programas credenciados, mas a lista não foi achada. | https://www.abmfr.com.br
ABRAN | Nutrologia | {NADA} | Lista de residências e estágios, sem avaliação. | https://abran.org.br/educacao/residencia-medica
BRASPEN | Nutrição parenteral e enteral | {NADA} | Nada sobre serviços de formação. | https://www.sbnpe.org.br
ABMS | Medicina do Sono | {NADA} | Lista de residências, sem avaliação. | https://abmsono.absono.com.br/residencia-medica
ANAMT | Medicina do Trabalho | {NADA} | O edital cita cursos credenciados, mas a lista atual não foi achada. | https://www.anamt.org.br
ABRAMET | Medicina do Tráfego | {NADA} | Só uma página de 2018. | https://abramet.com.br/
SBED | Dor | {NADA} | Só clínicas de atendimento. A lista de dor que mostramos é da SBA. | https://www.sbed.org.br/-centros-de-dor.php
ABMLPM | Medicina Legal | {NADA} | Só notícias. | https://abmlpm.org.br
SBMEE | Medicina Esportiva | {NADA} | Lista de residências, sem avaliação. | https://www.medicinadoesporte.org.br/residencia-medica/
Abrasco e ABRAMPAS | Medicina Preventiva e Administração em Saúde | {NADA} | Só materiais de ensino. | https://abrampas.org.br
SBRA e SBRH | Reprodução Assistida | {NADA} | Nenhuma lista achada nos dois sites. | https://sbra.com.br
MEC/CNRM | Todas as especialidades | {NADA} | Um decreto de 2024 prevê conceito por programa, mas nenhum foi publicado. | https://www.gov.br/mec/
""".strip().splitlines()]
BRUTOS = RAIZ / "dados/brutos/sociedades"


def rotulo(soc, c):
    """Texto curto para a tabela de notas: sempre com a sociedade, para ninguém comparar as escalas."""
    c = c.replace(" (o PDF não separa)", "").replace("Quartil", "quartil").replace("Não Elegível para 2025", "não elegível em 2025")
    return f"{soc.split('-')[0]}{' 2023' if soc == 'ABORL-CCF' else ''}: {c}"


def cidades():
    with tempfile.TemporaryDirectory() as t, zipfile.ZipFile(RAIZ / "dados/brutos/ibge/Localidades_Brasil_2022_gpkg.zip") as z:
        c = sqlite3.connect(z.extract(next(n for n in z.namelist() if n.endswith(".gpkg")), t))
        d = {(chave(a), b): a for a, b in c.execute("select distinct NM_MUN, SIGLA_UF from BR_localidades_2022")}
        c.close()
    return d


def vigencia(v):
    m = re.fullmatch(r"validade (\d\d)/(\d\d)/(\d{4})", v)
    fim = m and datetime.date(int(m[3]), int(m[2]), int(m[1]))
    m = re.fullmatch(rf"(?:\d{{4}} - |até )({'|'.join(MESES)}) de (\d{{4}})", v.lower())
    if m:      # vale até o fim do mês
        fim = datetime.date(int(m[2]) + (m[1] == "dezembro"), MESES.index(m[1]) % 12 + 2 if m[1] != "dezembro" else 1, 1) - datetime.timedelta(1)
    if fim and fim < CONSULTA:
        return v + " (vencida)"
    return v or "Sem data"


def main():
    s = pd.concat([pd.read_csv(BRUTOS / f"grupo_{g}.csv", sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False) for g in "abc"], ignore_index=True)
    s = s[(s.sociedade != "SBR") & (s.classificacao != "Descredenciado")].copy()      # SBR: termos proíbem. SBD: o site não mostra os descredenciados na tela
    s["tipo"] = s.tipo_classificacao.map(TIPOS)
    s.loc[s.classificacao == "Não reconhecido", "tipo"] = NEGADO
    s.loc[s.servico.str.contains("nome omitido"), "servico"] = "Serviço com nome de pessoa (nome omitido)"
    assert s.tipo.notna().all(), s[s.tipo.isna()].tipo_classificacao.unique()
    # Liga às notas antes de mexer nos nomes
    r = pd.read_parquet(RAIZ / "painel/dados/notas_residencia.parquet").drop(columns="classificacao_sociedade", errors="ignore")
    r["classificacao_sociedade"] = None
    liga = pd.read_csv(BRUTOS / "ligacao_enare.csv", sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    for (soc, esp), pares in liga.groupby(["sociedade", "especialidade"]):
        base = s[(s.sociedade == soc) & (s.especialidade == esp) & s.tipo_classificacao.isin(["classificação graduada", "temporário"])]
        for servico, inst, local in pares[["servico", "instituicao", "local"]].values:
            c = base[base.servico.str.replace("–", "-") == servico].classificacao
            alvo = r[(r.especialidade == esp) & (r.instituicao == inst) & r.cenario.str.contains(local, regex=False) & (r.tipo != "Ano adicional")].index      # a nota é do programa principal, não do ano a mais
            assert len(c) == 1 and len(alvo) == 1, (soc, servico, len(c), inst, len(alvo))
            assert pd.isna(r.loc[alvo[0], "classificacao_sociedade"]), (soc, servico)
            r.loc[alvo[0], "classificacao_sociedade"] = rotulo(soc, c.iloc[0])
    sede = dict(pd.read_csv(BRUTOS / "sba_sedes.csv", sep=";", encoding="utf-8-sig").values)      # do diretório da própria SBA
    ibge = cidades()
    s["cidade"] = s.cidade.map(lambda c: GRAFIA.get(c.upper(), c))
    s["cidade"] = [ibge.get((chave(c), u), c.title() if c.isupper() else c) for c, u in zip(s.cidade, s.uf)]
    s["servico"] = [f"{n} ({sede[n]})" if n in sede else re.sub(r"\s+", " ", n).strip() for n in s.servico]
    s["classificacao"] = s.classificacao.where(s.classificacao != "", "Só aparece na lista").str.replace("Quartil", "quartil")
    s["vigencia"] = s.vigencia.map(vigencia)
    s[["cidade", "uf"]] = s[["cidade", "uf"]].where(s[["cidade", "uf"]] != "", "Não informado")
    s = s[["sociedade", "especialidade", "servico", "cidade", "uf", "classificacao", "tipo", "vigencia", "url"]].drop_duplicates()
    s = s.sort_values(["especialidade", "sociedade", "servico"], key=lambda c: c.map(chave)).reset_index(drop=True)
    d = pd.DataFrame(SOCIEDADES, columns=["sociedade", "especialidades", "resultado", "como_ler", "site"])
    d["qt_servicos"] = d.sociedade.map(s.groupby("sociedade").size()).fillna(0).astype(int)
    assert d.sociedade.is_unique and set(s.sociedade) == set(d[d.resultado.isin([TEM, SO, INF])].sociedade)
    for nome, t in (("classificacao_sociedades", s), ("sociedades", d), ("notas_residencia", r)):
        t.to_parquet(RAIZ / f"painel/dados/{nome}.parquet", index=False)
        t.to_csv(RAIZ / f"powerbi/dados/{nome}.csv", index=False, encoding="utf-8")
    print(len(s), "linhas;", len(d), "sociedades;", d.resultado.value_counts().to_dict(), s.tipo.value_counts().to_dict())
    print(r.classificacao_sociedade.notna().sum(), "programas do Enare ligados", r.classificacao_sociedade.str.split(":").str[0].value_counts().to_dict())
    print(s[s.vigencia.str.contains("vencida")].groupby("sociedade").size().to_dict(), "vencidas")


if __name__ == "__main__":
    main()
