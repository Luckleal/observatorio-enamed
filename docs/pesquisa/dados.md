# Dados e atualização do Observatório Enamed

Pesquisa de 24/12/2026. Nenhum conjunto de dados foi baixado: os arquivos do Inep foram testados só por cabeçalho HTTP. Foram lidas páginas, notas e atos oficiais, e os microdados que já estavam no projeto.

Marcas usadas: **[V]** verifiquei na fonte ou nos arquivos locais. **[S]** suposição ou conhecimento geral, a confirmar.

## 1. Conclusões

1. **(Feito: a planilha já está em `dados/brutos/conceito` e o valor em uso é 67,6%.)** Era o próximo arquivo a obter: Conceito Enade Medicina 2025** (57 KB). Permite comparar 2025 e 2026 por curso e é o melhor teste para a divergência de 67,3% e 66,9%.
2. **Depois, o Censo da Educação Superior 2025** (272 MB) e a população do IBGE. O resto pode esperar.
3. **O arquivo de 2025 já mudou depois de publicado.** O Inep o regravou em 14/05/2026, com notas atualizadas. Vigiar só arquivos novos não basta: é preciso vigiar também os antigos.
4. **Os 66,9% continuam sem explicação confirmada.** A revisão de abril parecia a causa óbvia, mas os números de janeiro por categoria a tornam improvável (seção 5).
5. **Rotina recomendada:** verificação semanal no GitHub Actions, em repositório público, que avisa e não publica sozinha.

## 2. Fontes priorizadas

| Prioridade | Fonte | Último ano | Chave | Para que serve |
|---|---|---|---|---|
| **Usar já** | Microdados Enamed 2025 e 2026 | 2026 | CO_CURSO, CO_IES, município | Base do projeto |
| **Usar já** | Conceito Enamed 2026 | 2026 | Código do curso, IES, município | Resultado oficial por curso |
| **Usar já** | Conceito Enade Medicina 2025 | 2025, revisto em 07/07/2026 | Código do curso [S] | Evolução por curso |
| **Usar já** | Censo da Educação Superior | 2025 | CO_CURSO, CO_IES, município [S] | Vagas, matrículas, perfil, docentes |
| **Usar já** | IBGE: população municipal | 2026 | Município, 7 dígitos | Contexto e taxas por habitante |
| **Depois** | CNES: leitos e profissionais | API até pelo menos 06/2026; FTP até 11/2026 | Município, **6 dígitos** | Campo de prática na cidade |
| **Depois** | IDD, CPC e IGC | 2023 | Código do curso e da IES [S] | Histórico anterior ao Enamed |
| **Depois** | IBGE: PIB municipal | 2023 | Município, 7 dígitos | Contexto econômico |
| **Depois** | Cadastro e-MEC | Não verificado | Código do curso e da IES | Situação atual e atos do curso |
| **Depois** | Demografia Médica 2025 | 2025 | UF ou nome do município | Contexto e citação |
| **Em uso** | Enare (Ebserh e FGV) | 2025/2026 e 2026/2027 | Nome do hospital, sem código | Residência médica. Ver a seção "Nota de corte da residência" |
| **Fora** | Sisu | 2024 a 2026 | Código do curso e da IES [V] | Entrada na graduação: retirado do projeto em 25/12/2026. Os arquivos continuam em `dados/brutos/sisu/` |
| **Descartar** | Microdados do Enem | 2025 | Sem curso superior de destino [S] | 1 GB sem ligação direta |
| **Descartar** | Mensalidades | Sem base oficial encontrada | Nome da faculdade | Dados comerciais, difíceis de manter |

## 3. Detalhes por fonte

### Inep

| Arquivo | Formato e tamanho | Última gravação no servidor |
|---|---|---|
| [microdados_enamed_2026.zip](https://download.inep.gov.br/microdados/microdados_enamed_2026.zip) | ZIP com TXT, 13,4 MB | 16/12/2026 |
| [microdados_enamed_2025.zip](https://download.inep.gov.br/microdados/microdados_enamed_2025.zip) | ZIP com TXT, 9,3 MB | 14/05/2026 |
| [conceito_enamed_2026.xlsx](https://download.inep.gov.br/educacao_superior/indicadores/resultados/2026/conceito_enamed_2026.xlsx) | XLSX, 61 KB | 16/12/2026 |
| [conceito_enade_medicina_2025.xlsx](https://download.inep.gov.br/educacao_superior/indicadores/resultados/2025/conceito_enade_medicina_2025.xlsx) | XLSX, 57 KB | 07/07/2026 |
| [microdados_censo_educacao_superior_2025.zip](https://download.inep.gov.br/microdados/microdados_censo_educacao_superior_2025.zip) | ZIP, 272 MB | 26/11/2026 |
| [IDD_2023.xlsx](https://download.inep.gov.br/educacao_superior/indicadores/resultados/2023/IDD_2023.xlsx) | XLSX, 1,4 MB | 08/07/2025 |
| [CPC_2023.xlsx](https://download.inep.gov.br/educacao_superior/indicadores/resultados/2023/CPC_2023.xlsx) | XLSX, 3,1 MB | 04/09/2025 |
| [IGC_2023.xlsx](https://download.inep.gov.br/educacao_superior/indicadores/resultados/2023/IGC_2023.xlsx) | XLSX, 1,9 MB | 17/10/2025 |
| [microdados_enem_2025.zip](https://download.inep.gov.br/microdados/microdados_enem_2025.zip) | ZIP, 1,04 GB | 15/09/2026 |

Páginas de origem: [Enamed](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enamed), [Censo Superior](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-da-educacao-superior), [indicadores de qualidade](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/indicadores-educacionais/indicadores-de-qualidade-da-educacao-superior).

- **Censo:** não abri o dicionário. Confirme nomes de colunas e nível de detalhe antes de planejar tabelas. Para comparar com o Enamed, use o Censo do mesmo ano, sem tratar a associação como causa.
- **IDD, CPC e IGC:** as abas de 2025 e 2026 trazem apenas conceitos, sem IDD, CPC ou IGC [V]. Não encontrei ato que explique isso; não afirme que foram extintos para medicina.
- **Restrição metodológica:** os arquivos dos microdados não podem ser unidos por estudante. A união permitida é por curso [V, manual]. Correlações entre perfil e nota valem para cursos, não para indivíduos.
- **Licença:** o rodapé do Inep indica [CC BY-ND 3.0](https://creativecommons.org/licenses/by-nd/3.0/deed.pt_BR) para o conteúdo do site [V]. A cláusula "sem derivações" gera dúvida sobre republicar bases modificadas, e não achei licença específica para os microdados. Cite o Inep, publique código e agregados, aponte para o arquivo original e pergunte ao Inep antes de uso comercial.

### IBGE

- População: [tabela 6579](https://sidra.ibge.gov.br/tabela/6579), de 2001 a 2026, com [API em JSON](https://servicodados.ibge.gov.br/api/v3/agregados/6579/metadados). Testei uma consulta municipal de 2026 [V].
- PIB: [tabela 5938](https://sidra.ibge.gov.br/tabela/5938), até 2023, também por [API](https://servicodados.ibge.gov.br/api/v3/agregados/5938/metadados) [V].
- Os metadados informam a data de modificação de cada período, o que facilita detectar mudanças. A licença não foi verificada; cite o IBGE.

### CNES

- [API de Dados Abertos do SUS](https://apidadosabertos.saude.gov.br/v1/), em JSON, com rotas de leitos e profissionais. Leitos responderam para 06/2026 e voltaram vazios para 09, 10 e 11/2026 [V].
- FTP do DATASUS: `ftp://ftp.datasus.gov.br/dissemin/publicos/CNES/200508_/Dados/`, em DBC, com arquivos de 11/2026 [V]. É mais atual, mas o formato exige conversor.
- **Ligação:** o CNES usa seis dígitos. Remova o último dígito do código de município do Enamed.
- **Privacidade:** a rota de profissionais devolve o nome das pessoas. Guarde só contagens por município e ocupação, sem gravar os nomes.
- A API declara licença MIT; não está claro se ela cobre os dados ou só o serviço.
- Leitos na cidade não provam convênio com a faculdade.

### e-MEC, Demografia Médica e mensalidades

- **[e-MEC](https://emec.mec.gov.br/) e [Dados Abertos do MEC](https://dadosabertos.mec.gov.br/):** responderam 403 ao acesso automático. Não contornei o bloqueio. Consulte pelo navegador; não baseie a rotina neles.
- **Demografia Médica 2025:** [registro na USP](https://repositorio.usp.br/item/003249242). Há também um [PDF da FMUSP com cursos e vagas](https://fm.usp.br/fmusp/conteudo/fmusp-demografia_medica_no_brasil_-tabelas_e_graficos_-_dados_cursos_e_vagas_2024-2025.pdf), que recusou meu acesso. Licença não encontrada.
- **Mensalidades:** achei apenas levantamentos comerciais e o [teto do Fies](https://agenciagov.ebc.com.br/noticias/202507/fies-financiamento-semestral-em-medicina-sera-de-ate-r-78-mil). O teto não é a mensalidade.

## 4. Como detectar atualizações

### O que o servidor permite

| Teste | Resultado [V] |
|---|---|
| ETag, Last-Modified e Content-Length | Presentes nos arquivos testados |
| If-None-Match e If-Modified-Since | Respondem 304 quando nada mudou |
| Range | Responde 206; dá para retomar downloads |
| Arquivo inexistente | 404 com página HTML |
| Estabilidade | Uma falha de TLS na primeira tentativa; depois, 12 de 12 respostas corretas em sequência |
| Páginas gov.br | HEAD recebeu 403 e GET recebeu 200, sem ETag nem Last-Modified |

### Regras

1. **Não confie apenas no nome do arquivo.** O Censo passou de `microdados_censo_da_educacao_superior_2024.zip` para `microdados_censo_educacao_superior_2025.zip`. Leia os links da página e use o padrão de URL só como apoio.
2. **Leia as abas por ano.** O conteúdo delas não vem na página principal, mas em endereços próprios, como `.../indicadores-de-qualidade-da-educacao-superior/2026`.
3. **Não use a data do texto como prova.** A página informa que o Enamed 2025 foi atualizado em "14/05/2025", antes da prova. O servidor indica 14/05/2026.
4. **Compare o SHA-256 depois do download.** O ETag aponta uma possível mudança; o hash confirma se o conteúdo mudou.
5. **Leia o histórico de alterações do manual** a cada versão nova.

### Repetição e validação

- Até 5 tentativas, com esperas de 5, 15, 45, 120 e 300 segundos, mais uma variação aleatória.
- Repetir em falha de conexão, 429 e 5xx. Não insistir em 403 nem 404.
- Baixar para um arquivo temporário e retomar com Range, enviando `If-Range` com o ETag.
- Aceitar somente se o tamanho bater com Content-Length, o ZIP ou XLSX abrir sem erro e as colunas esperadas existirem.
- Só então substituir a versão ativa. Guardar a anterior.
- Conferir totais e comparar com a versão anterior. Mudança grande exige revisão humana.

SHA-256 dos arquivos atuais do projeto [V]:

| Arquivo | SHA-256 |
|---|---|
| microdados_enamed_2025.zip | `000d2c8d17ec6ee45ac259f82ba1cc80dad0d69eb60a9d8f85b405c57e95c40f` |
| microdados_enamed_2026.zip | `5ae20782c1ca7490c5488e0696eeb377562d2a8a7096fae60f841104fb01cd50` |
| conceito_enamed_2026.xlsx | `24532473ae8ba363a159a9b1799cd61108b3c9a749459de2c81a31275dc2566a` |

### Calendário de 2027

- **Não encontrei edital nem data de prova de 2027.** A [lista de atos de 2026](https://www.gov.br/inep/pt-br/centrais-de-conteudo/legislacao/enamed/2026), atualizada em dezembro, não traz nenhum.
- O exame passa a ser semestral em 2027, segundo o [Inep](https://www.gov.br/inep/pt-br/areas-de-atuacao/avaliacao-e-exames-educacionais/enamed) [V].
- A [Lei 15.527/2026](https://download.inep.gov.br/dou/2026/lei_n_15.527_de_06-11-2026-institui_enamed.pdf) prevê etapas ao fim do 4º, do 8º e do 12º semestres [V]. Não verifiquei quando cada uma começa.
- **Efeito no banco:** a chave da edição deve ser ano + semestre, não só ano. A tabela de etapas precisa aceitar novos valores.
- Referência, não previsão: em 2026 a prova foi em 13/09, a reaplicação em 18/10 e os resultados por curso saíram em 16/12.

## 5. Por que 67,3% e não 66,9%

**Resposta: não achei a explicação. Há hipóteses, e a mais intuitiva perdeu força.**

### Fatos

- O arquivo atual tem 39.257 presentes com resultado válido, um deles sem nota. São 26.436 proficientes em 39.256 notas, ou 67,34% [V].
- Em janeiro, o Inep divulgou [39.258 concluintes e 67%](https://www.gov.br/inep/pt-br/centrais-de-conteudo/noticias/enamed/divulgadas-avaliacao-dos-cursos-de-medicina-e-medidas-de-supervisao), número arredondado compatível com 67,3% [V].
- Os 66,9% aparecem na [comparação divulgada em dezembro de 2026](https://www.gov.br/inep/pt-br/centrais-de-conteudo/noticias/enamed/enamed-2026-aponta-melhoria-na-qualidade-da-formacao-medica-no-brasil), sem numerador, denominador ou explicação [V].
- O manual de 2025 registra, em 28/04/2026, notas atualizadas, exclusão de inscrições indevidas e inclusão de um participante [V].

### Teste da hipótese da revisão

| Categoria | Janeiro: participantes e % | Arquivo atual |
|---|---|---|
| Federal | 6.502 e 83,1% | 6.502 e 83,2% |
| Estadual | 2.402 e 86,6% | 2.402 e 86,6% |
| Municipal | 944 e 49,7% | 944 e 49,7%, somando a IES 4396* |
| Privada com fins lucrativos | 15.409 e 57,2% | 15.409 e 57,2% |
| Privada sem fins lucrativos | 12.960 e 70,1% | 12.960 e 70,1%, somando as comunitárias |

\* A IES 4396 está hoje como "Especial". Tratá-la como municipal em janeiro é inferência minha, apoiada no encaixe exato de participantes e percentual.

Essas categorias cobrem 38.217 pessoas e quase não mudaram. Para o total de janeiro ser 66,9%, os 1.041 concluintes restantes precisariam ter de 40% a 43% de proficiência. No arquivo atual, eles têm 56,5%. A revisão, portanto, dificilmente explica a diferença.

### Outras hipóteses

| Hipótese | Situação |
|---|---|
| Corte acima de 60, em vez de maior ou igual | Descartada: ninguém tem nota exatamente 60 |
| Incluir eliminados no denominador | Descartada: 26.436 em 39.277 ainda dá 67,3% |
| Incluir todos os inscritos | Descartada: dá 66,4% |
| Média simples dos cursos | Descartada: dá 69,5% |
| Só federais e privadas | Não fecha: dá 66,8% |
| Corte de 58 usado em dados prévios | Improvável: um corte menor aumentaria o percentual |
| Base ou definição de concluinte diferente na comparação de dezembro | **Possível, não provada** |

Um indício a favor da última: para 2026, uma [notícia oficial](https://agenciagov.ebc.com.br/noticias/202612/prounistas-e-cotistas-tem-desempenho-acima-da-media-no-enamed) fala em 27.440 concluintes avaliados, mas a planilha por curso soma 26.796, com 73,4% de proficientes. O Inep, portanto, usa mais de uma base.

### Como resolver

1. Somar participantes e proficientes na planilha Conceito Enade Medicina 2025.
2. Comparar com a versão de janeiro dos microdados. O Internet Archive registra uma cópia de 27/01/2026 com cerca de 9,07 MB; não a baixei.
3. Se não bastar, perguntar ao Inep pelo [Fala.BR](https://falabr.cgu.gov.br/) qual numerador e denominador geram 66,9%.

**Texto antigo, superado (hoje: 67,6% pela planilha oficial atual):** "67,3% calculados nos microdados revisados de 2025. O Inep divulgou 66,9% em dezembro de 2026; a diferença não foi esclarecida."

## 6. Onde agendar

| Opção | Limites atuais | Avaliação |
|---|---|---|
| **GitHub Actions, repositório público** | Runners padrão gratuitos; 6 h por job; 500 MB de artefatos e 10 GB de cache no plano Free | **Recomendado** |
| GitHub Actions, repositório privado | US$ 12 de uso por mês, cerca de 2.000 min em Linux de 2 núcleos | Suficiente, mas menos visível no portfólio |
| Agendador do Windows | Sem cobrança; depende do computador ligado | Plano B e arquivos grandes |

Fontes: [limites](https://docs.github.com/en/actions/reference/limits), [cobrança](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [agendamento](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), [Agendador do Windows](https://learn.microsoft.com/en-us/windows/win32/taskschd/task-scheduler-start-page).

Cuidados com o GitHub Actions:

- O horário pode atrasar, e execuções podem ser descartadas em picos. Evite o minuto zero.
- Em repositório público, o agendamento é desativado após 60 dias sem atividade.
- O Git bloqueia arquivos acima de [100 MiB](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github). Não versione os dados brutos: guarde o registro de versões e os agregados.
- Não testei se o Inep aceita conexões dos servidores do GitHub. **Faça esse teste antes de depender deles.**

## 7. Rotina proposta

| Frequência | Ação |
|---|---|
| Semanal, segunda às 7h17 de Brasília | Checar arquivos conhecidos, páginas de microdados, abas de indicadores, notícias e legislação |
| Diária, só nas semanas de resultado | Mesma checagem |
| Mensal | Checar IBGE e CNES |
| Semestral | Rever URLs, licenças e novas colunas |

Fluxo:

1. **Descobrir:** ler as páginas e extrair links de arquivos.
2. **Checar:** enviar HEAD com o ETag salvo. Se vier 304, encerrar.
3. **Baixar:** somente arquivos novos ou alterados, com repetição e retomada.
4. **Validar:** tamanho, integridade, colunas, chaves e totais.
5. **Comparar:** cursos incluídos ou removidos, participantes, proficientes e conceitos alterados.
6. **Avisar:** abrir uma issue com o resumo das diferenças.
7. **Publicar:** só depois de aprovação humana.

Registro mínimo por arquivo: `fonte`, `edicao`, `url`, `etag`, `last_modified`, `tamanho`, `sha256`, `baixado_em`, `validado`, `versao_anterior`.

Alertas obrigatórios: arquivo conhecido passou a 404; página sem nenhum link esperado; três falhas semanais seguidas; coluna removida; total nacional mudou mais de 0,1 ponto percentual.

## 8. Limites desta pesquisa

- Não abri o Censo 2025 nem as planilhas Conceito Enade 2025, IDD, CPC e IGC. Suas colunas precisam ser conferidas.
- e-MEC, Dados Abertos do MEC e o PDF da FMUSP recusaram o acesso.
- A apresentação do MEC sobre 2025 mostrou verificação antirrobô, que não tentei passar. Ela pode conter números úteis para a seção 5.
- A base do Sisu foi achada depois, usada por um dia e retirada em 25/12/2026.


## Atualização de 24/12/2026: arquivos baixados com autorização

| Arquivo em `dados/brutos/` | Fonte | SHA-256 |
|---|---|---|
| `conceito/conceito_enade_medicina_2025.xlsx` | [Inep](https://download.inep.gov.br/educacao_superior/indicadores/resultados/2025/conceito_enade_medicina_2025.xlsx) | `ef2843f31bc14f40cc8f1800fb51a9c0b8ce04f61286a6e91ce3b6dc4473b185` |
| `ibge/Localidades_Brasil_2022_gpkg.zip` | [IBGE, Localidades do Brasil 2022](https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/localidades/Localidades_do_Brasil/2022/) | `1d96d5f0b379972a506d4b18c3696af974fbe59f8f6680557cb3a6dd38a0eb57` |
| `ibge/malha_uf_topojson.json` | [IBGE, API de malhas v3](https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?formato=application/json&intrarregiao=UF&qualidade=minima) | `278d47030f97f691bb814c90b6e260362f0475a7a61d2f2db5ec51d7016daffb` |

**Conceito 2025 (substitui o item 1 dos próximos passos):**
- Mesmos 351 cursos. Participantes e proficientes iguais ao nosso cálculo em 348.
- Em 2 cursos, com 251 participantes no total, a planilha não traz proficientes nem conceito. Nos microdados eles somam 86 proficientes. O terceiro tem 1 participante sem nota e está como "SC".
- Soma oficial publicada: 26.350 proficientes. Sem os 3 cursos, são 26.350 em 39.005, ou 67,6%.
- Por isso a planilha **não explica** os 66,9% divulgados.

**Coordenadas:** `scripts/coordenadas.py` ligou os 352 cursos de 2026 à sede do município pelo código do IBGE; nome e UF conferem em todos. O ponto é a sede do município, não o endereço do curso.

**Resultados suspensos:** segundo a aba "Atualizações", os 2 cursos sem proficientes estão suspensos por decisão judicial (22/06 e 07/07/2026). O projeto deixou de exibir o valor calculado deles e passou a usar só a planilha oficial em 2025.


## Residência médica

Acesso em 24/12/2026. [V] = aberto e conferido. [B] = visto só em busca ou em site de terceiros.

**Resumo:** a base completa existe no painel público do MEC, mas ele não oferece download. O arquivo que foi possível baixar, do Ministério da Saúde, cobre só os programas com bolsa federal. Ele **não** representa todas as residências do país.

### Fontes

| Fonte | Data dos dados | Formato e tamanho | O que traz | O que não cobre | Licença ou termos |
|---|---|---|---|---|---|
| [V] [Painel da Educação em Saúde, Residência Médica (MEC)](https://app.powerbi.com/view?r=eyJrIjoiM2EwMjdhZGMtMTA2MC00ZWRiLWIwYzEtZjBkNmRlODM1NzZiIiwidCI6ImI4YzI1OTMyLTVlNzYtNGIyYi05YzUzLWQ0MTc0NWU5YzkyZCJ9). Origem declarada: SisCNRM e IBGE | Atualizado em 05/05/2026; versão 2.7, publicada em 22/05/2026 | Power BI público, sem opção de exportar encontrada | UF, município, instituição, especialidade, situação, vagas autorizadas e ocupadas; totais de R1 a R7 | Não vi CNPJ, código e-MEC, CNES nem validade | O painel não informa licença |
| [V] [SIG-Residências, médica 2026 (Ministério da Saúde)](https://dadosabertos.saude.gov.br/dataset/pro_residencia_sig_residencias) | Ano de referência 2026; arquivo de 24/07/2026 | CSV em ZIP, 192.925 bytes | Programas com bolsa do Ministério da Saúde, com CNPJ e código do IBGE | Programas sem bolsa federal, vagas autorizadas, situação, validade | CC BY-ND 3.0, segundo o rodapé do portal |
| [V] [Pró-Residência Médica, MGDI](https://dadosabertos.saude.gov.br/dataset/mgdi-proresidencia-medica) | Maio e julho de 2026 | CSV, JSON, XML | Totais por estado (li só a descrição; não baixei) | Instituição e programa | A mesma do portal |
| [B] [Dados Abertos do MEC, Programa de Residência Médica](https://dadosabertos.mec.gov.br/programa-de-residencia-medica) | A busca indicava atualização de cerca de 826 dias atrás | Não confirmado | Vagas por instituição e especialidade, segundo a descrição | Não confirmado | Não confirmado |
| [B] SisCNRM | Não confirmado | Consulta em site | Cadastro de origem | Não confirmado | Não confirmado |
| [B] [Atos autorizativos da CNRM](https://www.gov.br/mec/pt-br/residencia-medica/atos-autorizativos/arquivos/AtosAutorizativosCNRM6SessaoJunho2026.pdf) | Por sessão | PDF | Decisões de cada sessão, com vagas por ano | Quadro nacional consolidado | Não verificado |
| [B] Enare (editais) | Anual | PDF | Vagas de um processo seletivo | Instituições fora do Enare | Não verificado |

Bloqueios, não contornados: Dados Abertos do MEC, SisCNRM e painel.mec.gov.br responderam 403; no primeiro, confirmei que é verificação antirrobô. As páginas de residência em gov.br/mec mostraram captcha. A API do dados.gov.br respondeu 401. O link do painel foi achado em [reportagem](https://med.estrategia.com/portal/atualidades/vagas-de-residencia-medica-ociosas-confira-a-relacao-de-vagas-autorizadas-e-ocupadas/); o conteúdo se identifica como MEC, mas não confirmei o link em uma página gov.br.

### Arquivos em `dados/brutos/residencia/`

| Arquivo | Bytes | SHA-256 |
|---|---|---|
| [`pro-residencias-prm_2026_csv.zip`](https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/sgtes/pro-residencias/csv/pro-residencias-prm_2026_csv.zip) | 192.925 | `7bfd2dea25545b413b09330cb262ef47dc9dd24939fa218e2a19058c31c59032` |
| [`Metadados_Medica_2026.xlsx`](https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/deges/sig_residencias/xlsx/Metadados_Medica+2026.xlsx) (dicionário) | 21.078 | `98a150a119703ed8612b9345028713353ba4818793a3868d1144b4959e54eda2` |

CSV do SIG: última modificação em 24/07/2026, ETag `f9366ad4a5f889081640896bc8f3351a`. O teste do ZIP passou. CSV em UTF-8, separado por `;`, com vírgula decimal.

### Cobertura

| Medida | SIG-Residências (calculado) | Painel do MEC, 05/05/2026 (lido na tela) | SisCNRM, 2025, em [apresentação no Senado](https://legis.senado.leg.br/sdleg-getter/documento/download/e3f976a4-2d41-4957-bccf-9f192f5f4379) [V] |
|---|---|---|---|
| Programas | 5.754 linhas | 8.548 | 7.875 |
| Instituições | 891 CNPJs (684 raízes) | 1.224 | 1.120 |
| Municípios | 314 | não lido (349 em [site de terceiros](https://residenciamedica.med.br/dados/)) | não informado |
| UFs | 27 | não contei | não informado |
| Vagas autorizadas | não traz | 80.803 | 75.471 |
| Vagas ocupadas | não traz | 58.545 | 54.402 |
| Residentes ativos com bolsa federal | 35.513 | não se aplica | não se aplica |

- As linhas do SIG equivalem a 67% dos programas do painel. É uma comparação de tamanho: as definições e as datas diferem, e não cruzei programa a programa.
- O painel é coerente com a série oficial: 7.294 programas em 2024, 7.875 em 2025 e 8.548 em 2026.
- Vagas autorizadas no painel: R1 28.751; R2 28.719; R3 19.221; R4 3.271; R5 819; R6 17; R7 5. Ocupadas em R1: 25.798.
- A [Demografia Médica](https://amb.org.br/wp-content/uploads/2025/02/RM_DemografiaMedica.pdf) [V] conta 24.210 vagas de R1 autorizadas e 19.551 ocupadas em 2024. Ela corrige os registros da CNRM e avisa que não é comparável com divulgações anteriores.
- Situações no painel: Aprovado, Diligência, Exigência, Supervisão e Vencido. O total de 8.548 inclui todas; não contei cada uma.

### Colunas e qualidade do SIG-Residências

`ano_referencia`, `co_uf`, `sg_uf`, `co_ibge`, `municipio`, `nu_cnpj`, `no_razao_social`, `no_fantasia`, `tipo_programa`, `programa`, `duracao`, `bolsas_financiadas`, nove colunas de sexo e raça/cor, `ingresso`, `egresso`.

- Chave única: `nu_cnpj` + `programa`. Não há linhas repetidas. Todos os CNPJs têm 14 dígitos e todos os municípios existem no IBGE.
- `co_ibge` tem 6 dígitos; o projeto usa 7. Compare os 6 primeiros.
- `no_fantasia` está vazio em 1.277 linhas; use a razão social.
- `bolsas_financiadas` é o número de residentes ativos com bolsa, **não** o de vagas.
- 1.060 linhas têm zero ativos. Em 988, ingressos e egressos também são zero. O dicionário não explica; não trate como programa fechado.
- O município é o da sede da instituição, não o local de prática.
- `tipo_programa` separa 4.690 especialidades, 839 áreas de atuação e 225 anos adicionais.
- **Privacidade:** não há nomes nem CPF. Mas 528 linhas têm um único residente ativo, e as colunas de sexo e raça/cor descrevem essa pessoa. Não carregue nem publique essas nove colunas.

### Ligação com as faculdades

- Nenhuma das duas fontes traz código e-MEC ou CNES. O Enamed usa `CO_IES`, sem CNPJ. **Hoje a ligação segura é só por município.**
- No SIG, 196 dos 236 municípios com curso no projeto (2025 e 2026) têm ao menos uma linha.
- O CNPJ do SIG é da instituição que oferece a residência, muitas vezes um hospital. Um cadastro com CNPJ da mantenedora e `CO_IES` ligaria só parte dos casos. O e-MEC seria o candidato, mas não consegui abri-lo.
- Estar no mesmo município não prova vínculo entre faculdade e residência. Não ligue por nome sem revisão manual.
- O [CNES](https://dadosabertos.saude.gov.br/dataset/cnes-cadastro-nacional-de-estabelecimentos-de-saude) poderia dar o endereço dos hospitais (ZIP de 57 MB). Não baixei: o cadastro pode incluir consultórios em nome de pessoas e contatos. No mapa, use a sede do município.

### Como obter a base completa

1. **Preferível:** pedir ao MEC, pela Fala.BR, a tabela do painel em CSV, com CNPJ, código da instituição, município, especialidade, situação, validade e vagas autorizadas e ocupadas de R1 a R7, sem dados de pessoas. O pedido exige conta da pessoa usuária.
2. **Dados Abertos do MEC:** a pessoa pode abrir a página no próprio navegador, passar pela verificação e baixar o arquivo. Confira a data: ele pode estar defasado.
3. **Leitura do painel:** a tela carregou 20 linhas por vez. Seriam cerca de 430 rolagens para 8.548 programas (estimativa). Não achei termos que permitam ou proíbam a coleta. Não extraí a tabela.

### Recomendação

- **Fonte de referência:** painel do MEC, para os totais nacionais, com data e link.
- **Para a lista e o mapa agora:** SIG-Residências, com o título "Programas de residência com bolsa do Ministério da Saúde". Não use "todas as residências".
- **Quando a tabela do MEC chegar:** ela passa a ser a base da página. Vagas por programa e situação só existem nela.
- **Licença:** a CC BY-ND pede atribuição e restringe a distribuição de versões modificadas. Confirme com o Ministério da Saúde antes de publicar uma versão tratada.

## Nota de corte da residência (Enare 2025/2026)
Obtido em 25/12/2026 no site oficial do [Enare 2025/2026](https://enare2025-ebserh.conhecimento.fgv.br/candidatos-med-acesso-direto/) (FGV e Ebserh). [V]

| Fonte | Data | Uso | SHA-256 |
|---|---|---|---|
| Resultado final das oportunidades de escolha, acesso direto (PDF, 2.049 páginas) | 05/02/2026 | Menor nota por programa. **Não guardado:** traz nome, inscrição e nascimento | `dda1f57c…b49b0b` |
| Resultado final, pré-requisito, ano adicional e área de atuação (PDF, 257 páginas) | 05/02/2026 | O mesmo | `d7d65eee…067bf` |
| `enare_2025_vagas_medica-ad.csv` | 22/01/2026 | Cidade, local de prática e vagas | `4fab9e95…3b482f` |
| `enare_2025_vagas_medica.csv` | 22/01/2026 | O mesmo | `970ef42b…163067` |
| `enare_2026_vagas.json`, do [mapa de vagas 2026/2027](https://enare2026.conhecimento.fgv.br/vagas/) | obtido em 25/12/2026 | Hospitais e vagas da edição em andamento. Só vagas, sem pessoas | `9095adb2…c9c0cb` |

- **Cobertura:** 1.952 programas, 208 instituições, 121 especialidades, 7.420 vagas. 1.849 têm nota; em 103 ninguém escolheu. Seis programas com zero vaga e só lista de espera ficaram fora.
- **Definição:** menor nota final entre quem ocupou vaga da ampla concorrência após a 3ª oportunidade. A matrícula e a lista de espera podem mudar o valor.
- **Não é uma barreira exata:** em 163 programas, alguém da reserva tem nota maior que a menor aprovada, porque quem escolheu na 1ª oportunidade manteve a vaga.
- **Vagas de cota não preenchidas** passam para a ampla: em 631 programas há mais aprovados na ampla que vagas da ampla.
- **Programas repetidos:** seis combinações iguais em instituição, local, tipo e especialidade tinham mais de uma linha de vagas. Foram somadas, e a nota é a menor do conjunto.
- **Local de prática:** sete programas tinham local diferente nas duas fontes e foram ligados por instituição, tipo e especialidade.
- **Conferência:** dois leitores de PDF diferentes deram os mesmos 1.849 programas, 5.303 aprovados e a mesma soma das notas.
- **Fora:** cotas (grupos pequenos, dado sensível), residência multiprofissional e seleções próprias (USP, SUS-SP e outras). Sites de cursinhos não foram usados.
- **Próxima edição:** Enare 2026/2027, com escolha prevista para o início de 2027. Conferir o [site](https://enare2026.conhecimento.fgv.br/) e a licença de reuso antes de publicar.

### Hospitais e as duas edições
- **2026/2027:** 2.211 programas médicos, 8.295 vagas, 242 instituições. Ainda sem nota: a escolha é no início de 2027.
- **Ligação:** a fonte não traz código. O nome é comparado sem acento nem sigla, dentro do estado, com uma lista escrita à mão em `scripts/vagas_enare.py`. Resultado: 394 pares de nome e cidade (366 nomes); 256 nas duas edições, 48 só em 2025/2026 e 90 só em 2026/2027.
- **Nome que some não prova saída:** hospitais universitários ora aparecem com o próprio nome, ora com o da universidade.
- **Quando a fonte não nomeia o hospital,** vale a instituição (universidade, secretaria, prefeitura). Por isso a lista não tem só hospitais.
- **Cidade:** é a da prática. Em 2026/2027 a fonte costuma dar a da sede; usamos a da edição anterior quando o hospital é o mesmo. Toda cidade foi conferida com o IBGE. Uma unidade em Araporã (MG) vinha com o estado da sede (GO). O Hospital Metropolitano (BA) vinha com uma mensagem de erro no lugar da cidade em 2025/2026; usamos Lauro de Freitas, do mapa oficial de 2026/2027.
- **Mesmo nome, hospitais diferentes:** o São João Batista de Macaé (RJ) não é o de Volta Redonda (RJ). Ligar por nome e estado junta os dois; por isso o caso está escrito no código.
- **Reserva militar:** 144 vagas em 2025/2026 e 136 em 2026/2027. A fonte conta à parte: não estão no total de vagas.
- **Bônus:** 363 dos 5.303 aprovados na ampla têm nota com bônus, 170 deles por decisão judicial provisória (sub judice). Esses números vêm da coluna "Bonificação", que erra em poucas linhas. Pela conta da nota (final acima de 10 vezes a da prova), que os painéis usam, são 366, em 266 programas; em 111, a nota de corte é de quem teve bônus (em 8 deles, alguém sem bônus tirou a mesma nota). Na nota do último convocado, são 50 (3 com empate). Os painéis só marcam essas notas com asterisco. A lista já é pública. A decisão judicial continua só como aviso geral.
- **Só MFC não dá para separar:** o item 10 do edital dá os mesmos 10% a quem concluiu residência em Medicina de Família e Comunidade e a quem participou do Provab, e a lista não diz qual.
- **Um só aprovado:** em 630 programas a nota de corte é a de uma única pessoa. Ela já está na lista oficial, pública e com nome; mostramos só o valor, sem ligação com a pessoa.

## Convocados do cadastro reserva (Enare 2025/2026)
- **Fonte:** convocações por instituição no [site do Enare](https://enare-ebserh-2025.conhecimento.fgv.br/publico/instituicoesMedica), obtidas em 25/12/2026, cruzadas pela inscrição com a lista final da 3ª oportunidade.
- **Script:** `scripts/convocados_reserva.py`. Os nomes dos arquivos no site trazem o nome das pessoas: leia só em pasta temporária e guarde só o total.
- **Resultado:** 4.997 pessoas convocadas da reserva médica; nota do último convocado em 1.118 linhas. Regras e limites na aba "Como ler" da planilha.
- **Nos painéis:** `scripts/ultimo_convocado.py` leva a nota a 1.062 programas (4.772 convocados). Ficam só na planilha as 55 linhas da Lista de Espera Nacional, sem local de prática, e Neurocirurgia na Universidade Federal do Paraná, sem vaga na tabela oficial.

## Classificação das sociedades médicas
- **Fonte:** site de cada sociedade, lido em 26/12/2026. Endereços, datas e modo de ler estão em `scripts/sociedades.py`; dúvidas de cada lista, em `dados/brutos/sociedades/*_fontes.md`.
- **Resultado:** 72 linhas de sociedades e órgãos. Quatro publicam nota ou nível (CBR, SBA, SBCT e ABORL-CCF), 21 só dizem quem é credenciado, 5 têm lista informativa e 37 não têm lista que achássemos. Quatro sites não abriram para leitura automática e uma sociedade (SBR) proíbe coletar e republicar.
- **Tabela:** 2.421 registros, 420 com nota ou nível. Os 5 "descredenciados" da SBD ficaram fora: o site os esconde na tela.
- **Ligação com o Enare:** 87 programas (CBR 35, SBA 28, ABORL-CCF 19, SBCT 5), 85 com nota ou nível e 2 "não elegíveis em 2025" na SBA. Está em `ligacao_enare.csv`, escrita à mão por nome e cidade, só no programa principal. Na dúvida, vazio. O diretório de centros da SBA confirmou os hospitais que a lista chama pelo nome de uma pessoa.
- **Limites:** as escalas não se comparam. A da ABORL-CCF é de novembro de 2023. Muitas listas não dizem a cidade ou o estado: aparece "Não informado".
- **Licença:** nenhuma sociedade informa licença de reuso. Os dados ficam só no computador, fora do repositório.
