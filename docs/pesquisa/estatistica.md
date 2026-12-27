# Estatística e qualidade: o que o Observatório pode afirmar

Todos os números saem de `scripts/validacao_estatistica.py` (cerca de 3 segundos), exceto os citados com link. O script só lê os brutos e só imprime agregados por curso. Situação em 24/12/2026.

## Decisões em resumo

1. **% proficiente de 2026 vem sempre da planilha oficial**, nunca do ARQ3. Nacional: 19.669 / 26.796 = **73,4%**.
2. **Diagnóstico por área de 2026** só com a regra alta / média / oculto: **281 / 32 / 39** cursos.
3. **Denominadores por área em 2026: 16, 15, 14, 16, 13, 10, 10** (soma 94). `separar_concluintes.py` usa 16 e 15 em Pediatria e Medicina da Família e precisa de correção.
4. **Comparação justa só com 2025.** Em 2026 os arquivos de perfil misturam o 4º ano.
5. **Sem ranking de posições.** Mostrar valor, intervalo e número de participantes.

## 1. Reprodução

| Item | Informado | Reproduzido |
|---|---|---|
| Concluintes / 4º ano em 2026 | 27.440 / 30.440 | confere |
| Inscritos com corte global 2027/1 | 303 de 352 | confere |
| Participantes | 299 de 352 | 299 de **342** |
| Proficientes | 307 de 352 | 307 de **342** |
| Nacional 2026 | 73,4% | confere |
| Nacional 2025 (microdados) | 26.436 / 39.256 = 67,3% | confere |

Dez dos 352 cursos são "SC" (1 a 3 inscritos, sem resultado divulgado); por isso o denominador correto é 342. Os três totais batem juntos em 296 cursos. O número de inscritos da planilha é igual ao de `TP_INSCRICAO = 1` do ARQ1 nos 352.

O corte global soma 27.795 participantes, contra 26.796 oficiais: há excesso líquido de 999 pessoas. Não o use para calcular o nacional.

## 2. Separação de concluintes

**Método.** Em cada curso, escolhe-se a data de conclusão que reproduz o número de concluintes do ARQ1. Sem data exata, aceita-se a mais próxima se a diferença for de até 3 pessoas e 3%; senão, volta-se a 2027/1. Só o total de inscritos ajusta o corte. Participantes e proficientes da planilha ficam para o teste.

| Total igual ao oficial | Corte global | Corte por curso |
|---|---|---|
| Inscritos (352) | 303 | **312** |
| Participantes (342) | 299 | **308** |
| Proficientes (342) | 307 | **313** |
| Erro absoluto somado, inscritos | 1.952 | 1.501 |
| Erro absoluto somado, proficientes | 655 | 376 |

O ganho é modesto: 9 cursos, dos quais 2 só têm concluintes. Dos 8 recuperados com resultado, 7 passam no teste. O curso 1267038 bate em inscritos e falha nos proficientes: exemplo real de ajuste excessivo.

**O que o acerto não prova.**
- Totais iguais admitem trocas compensadas. Uma troca de um concluinte por um aluno do 4º ano mantém o total de proficientes em cerca de 38% dos casos (73,2% e 23,7% de proficientes nos grupos, supondo independência).
- Entre 296 cursos com inscritos exatos e 4º ano presente, só 1 falhou no teste. Isso sugere poucas trocas, mas não garante a classificação de cada linha.
- A chance de um corte acertar por acaso um total errado próximo é de cerca de 2,3% por curso.
- Não se deve ampliar a busca para combinações arbitrárias de datas nem usar a nota para escolher o corte: isso fabrica acertos.

**Limite dos dados.** Em vários cursos todos têm a mesma data (108884, 1518, 2304, 5000980, por exemplo). Nenhum corte os separa. A data é lançada pelo coordenador, e há anos como 2045 e 2064.

## 3. Diferença de 2025: 67,3% contra 66,9%

**Causa provável, não provada:** os microdados locais são uma versão revista. O histórico do `manual_2025.txt` registra versão original em 16/01/2026 e, em 28/04/2026, "atualização das informações de participantes que tiveram as notas atualizadas", exclusão de inscrições indevidas e inclusão de um participante. O percentual divulgado é de janeiro.

Evidências:
- A imprensa noticiou [67% de 39.258 concluintes](https://www.correiobraziliense.com.br/euestudante/ensino-superior/2026/01/7335976-exame-nacional-revela-falhas-na-formacao-medica.html). Hoje há 39.257 presentes e 39.256 com nota. O denominador quase não mudou.
- 66,9% de 39.258 corresponde a 26.244 a 26.283 proficientes. Faltam **153 a 192** pessoas líquidas.
- Não é a nota de corte. As notas andam em degraus de um acerto (59,2; 60,1; 61,1): o corte vizinho daria 70,7% ou 63,8%. O corte de 58, [erro reconhecido pelo Inep na prévia](https://www.folhape.com.br/noticias/enamed-4-em-cada-10-medicos-se-formam-sem-qualificacao-minima-em/463108/), daria 73,9%.
- Não é o denominador de inscritos (66,4%) nem o filtro por data de conclusão testado (70,2% até 2025/2; 67,4% até 2026/1).

**Falta para confirmar:** a planilha oficial de 2025 por curso ou os microdados de janeiro. Nenhum está na pasta. A [comunicação de dezembro de 2026](https://agenciagov.ebc.com.br/noticias/202612/prounistas-e-cotistas-tem-desempenho-acima-da-media-no-enamed) ainda usa 66,9%.

**Superado (hoje: 67,6% pela planilha oficial atual). Texto antigo para o painel:** "66,9% (divulgado) | 67,3% (microdados revistos em abril de 2026)". Nunca misturar as duas fontes numa série.

## 4. Diagnóstico por área

### Denominadores

Deduzidos dos vetores de acerto: o sistema fecha com erro zero nos cadernos regulares.

| Área | 2025 | 2026 | Dicionário 2026 |
|---|---|---|---|
| Clínica Médica | 19 | 16 | 16 |
| Pediatria | 18 | **15** | 16 |
| Cirurgia Geral | 17 | 14 | 14 |
| Ginecologia e Obstetrícia | 17 | 16 | 16 |
| Medicina da Família e Comunidade | 19 (com Saúde Coletiva) | **13** | 15 |
| Saúde Coletiva | não separada | 10 | 10 |
| Saúde Mental | não separada | 10 | 10 |
| Total | 90 | 94 | 97 |

O dicionário parece trazer o máximo entre aplicação e reaplicação. Usá-lo reduz Medicina da Família em 13% e Pediatria em 6% do valor, criando uma falsa fraqueza nacional.

### Regras de tratamento

- **Anulados (6) e desconsiderados (8):** fora do numerador e do denominador.
- **Reaplicação (cadernos 8 e 9):** fora do diagnóstico por área. É outra prova, com 93 itens, e a divisão por área não pôde ser deduzida (55 e 67 presentes). Afeta 78 alunos selecionados. Eles continuam no % proficiente, pois a nota é equalizada.
- **Ausentes e eliminados:** excluir com `NT_GER` vazio. O zero deles não é desempenho; incluí-los derruba a média de Clínica Médica em 1,7 ponto.
- **2025 e 2026 por área não são comparáveis:** mudam as áreas e os itens, e acertos brutos não são equalizados.
- **Áreas não se comparam pelo valor bruto:** a dificuldade dos itens difere. Usar a distância do curso até a referência nacional da mesma área.

### Regra de confiabilidade (2026)

| Nível | Critério | Cursos | Participantes |
|---|---|---|---|
| **Alta** | três totais iguais aos oficiais e pelo menos 30 participantes | **281** | 23.240 |
| **Média** | três totais iguais e 20 a 29 participantes (18), ou diferença de até 3 pessoas e 3% em cada total, com 20 ou mais (14) | **32** | 1.685 |
| **Oculto** | demais | **39** | 1.871 |

Ocultos: 10 "SC", 4 com menos de 20 participantes e 25 cuja contagem não fecha. "Oculto" refere-se só ao diagnóstico por área: o conceito oficial continua visível. Texto sugerido: "Os dados públicos não permitem separar com segurança concluintes e alunos do 4º ano neste curso". A culpa não é do curso.

Os limites de 20, 30 e 3% são escolhas de prudência, não normas do Inep. Com 3% de contaminação e distância de até 20 pontos entre os grupos, o erro na média de uma área seria de cerca de 0,6 ponto.

### Referência nacional (281 cursos de nível alto)

| Área | Média % | Cursos p10 a p90 | Margem de 95% mediana |
|---|---|---|---|
| Clínica Médica | 62,4 | 55,8 a 70,3 | ±3,3 |
| Pediatria | 68,5 | 61,9 a 76,0 | ±3,5 |
| Cirurgia Geral | 66,0 | 61,1 a 72,4 | ±3,0 |
| Ginecologia e Obstetrícia | 68,3 | 61,0 a 77,4 | ±3,6 |
| Medicina da Família e Comunidade | 65,0 | 59,3 a 72,3 | ±3,4 |
| Saúde Coletiva | 70,8 | 62,7 a 79,1 | ±3,6 |
| Saúde Mental | 65,9 | 59,4 a 73,1 | ±3,3 |

A margem cobre a variação entre alunos, não a escolha dos 10 a 16 itens. São 1.967 comparações curso x área: 1.028 passam de 5% sem correção e 910 após Benjamini-Hochberg. Destacar uma área só se passar na correção **e** a distância for de pelo menos 5 pontos (limite prático proposto).

## 5. Incerteza e comparação

### Intervalo para % proficiente

Usar **Wilson de 95%** com proficientes e participantes oficiais. O exame é censitário, então o percentual do ano é exato para quem fez a prova. O intervalo responde a outra pergunta: quanto o número oscilaria com turmas semelhantes. Ele supõe alunos independentes e tende a ser otimista.

| Participantes | Cursos | Largura mediana |
|---|---|---|
| menos de 30 | 26 | 30 pontos |
| 30 a 49 | 71 | 24 |
| 50 a 99 | 163 | 19 |
| 100 ou mais | 82 | 14 |

Em **329 de 342** cursos o intervalo toca mais de uma faixa do conceito. O conceito é oficial e válido como regra; a diferença entre faixas vizinhas não prova diferença de qualidade.

### Cursos pequenos

- Menos de 20 participantes: valor oficial com aviso, sem área e fora de comparações.
- 20 a 29: aviso "turma pequena".
- Para ordenar ou colorir mapas, usar o valor encolhido: `(proficientes + 0,734 x 8,9) / (participantes + 8,9)`. Muda no máximo 9,2 pontos. Mostrar sempre o oficial ao lado.

### Comparação justa

Regressão no nível do curso, ponderada por participantes: % proficiente explicado por renda familiar acima de 10 salários mínimos, mãe com ensino superior, ingresso por ação afirmativa e idade média. Cada curso é previsto por um modelo que não o usou. São agregados por `CO_CURSO`; nenhum aluno é ligado entre arquivos.

Resultado em 2025 (348 cursos):
- O perfil explica **49%** da variação fora da amostra. Acrescentar pública/privada não melhora (49%).
- Erro absoluto mediano de 9,2 pontos.
- Fora do intervalo de previsão de 95%: 7 acima e 11 abaixo. Por acaso esperam-se cerca de 17. **Após correção, nenhum curso se destaca.**

Conclusão: o modelo serve para dar contexto ("cursos com perfil parecido ficaram entre X e Y"), **não para apontar cursos acima ou abaixo do esperado**. O perfil também pode refletir seleção na entrada, e controlá-lo pode esconder efeito do próprio curso.

Em 2026 não se deve calcular: os ARQ5 a ARQ23 não informam o tipo de aluno, e o 4º ano é 51% das linhas no curso mediano. A idade média cai de 27,2 para 26,2 nos mesmos cursos.

`viabilidade.py` rotula `QE_I08` como renda. Essa pergunta é a situação financeira; a renda familiar é `QE_I09` (ARQ15).

### Falácia ecológica

É concluir sobre pessoas a partir de médias de grupos. Em 2025, cursos com mais ingressantes por ação afirmativa têm mais proficientes (correlação 0,43). Isso não mostra que esses alunos foram melhores nem que a política causou o resultado: tais cursos diferem em seleção, financiamento e tipo de instituição. Como os arquivos não se ligam por aluno, estes microdados não resolvem a dúvida.

**Não se pode afirmar:** causa; qualidade de um médico; qualidade geral do ensino; valor agregado (não há medida de entrada); evolução de alunos entre 4º ano e conclusão (são turmas diferentes); melhora do ensino apenas pela alta de 2025 a 2026.

## 6. Frases do painel

| Permitida | Proibida |
|---|---|
| "Em 2026, 73,4% dos concluintes participantes atingiram o padrão (Inep)." | "73,4% dos médicos são competentes." |
| "33 de 34 participantes atingiram o padrão; intervalo de X a Y." | "É o 3º melhor curso do Brasil." |
| "Neste curso, Pediatria ficou N pontos abaixo da referência nacional da área." | "O curso ensina mal Pediatria." |
| "Estimativa: a separação dos concluintes foi deduzida e confere com os totais oficiais." | "Dado oficial do Inep por área." |
| "Os dados não permitem separar os grupos neste curso." | "O curso escondeu dados" ou "tem dados irregulares." |
| "Cursos com maior idade média tiveram, em média, menor % proficiente." | "Alunos mais velhos vão pior." |
| "Cursos com perfil parecido ficaram entre X e Y em 2025." | "O curso agrega valor" ou "rende abaixo do que deveria." |
| "O percentual nacional passou de 66,9% (divulgado) para 73,4%." | "O ensino médico melhorou 6,5 pontos." |
| "Diferença dentro da margem de incerteza." | "A é melhor que B" com intervalos sobrepostos. |
| "Conceito 2 na edição de 2026." | "Curso reprovado", "perigoso", "fábrica de diploma". |

Todo cartão de curso deve trazer fonte, ano, participantes, nível de confiabilidade e o selo "oficial" ou "estimativa do projeto".

## Limitações desta análise

- A classificação das linhas nunca foi conferida contra uma fonte por aluno; isso exigiria o Sedap, do Inep.
- A explicação de 2025 é inferência a partir do histórico de versões.
- As notas técnicas do Inep não foram lidas; o corte de 60 foi confirmado pelos totais por curso.
- Os limites práticos (20, 30, 3%, 5 pontos) são propostas e podem ser revistos.

## Nota de corte da residência: o que se pode dizer
- É a menor nota de quem ocupou vaga da ampla concorrência após a 3ª oportunidade. A lista de espera pode terminar com nota diferente.
- Não é uma barreira exata, nem prevê a próxima edição. Não estime chance de aprovação.
- Pode incluir bônus de 10% do edital; o asterisco (*) marca essas notas. Compare programas da mesma especialidade e do mesmo tipo, nunca hospitais inteiros.
- Menor e maior corte de um hospital juntam especialidades diferentes: descrevem o intervalo, não o hospital. Não faça média.
- Não ligue a nota ao conceito da faculdade no Enamed: não há dado que una as duas coisas.
- "Sem nota" não é zero e não entra em conta nenhuma.

## Classificação das sociedades: o que se pode dizer
- Cada sociedade mede uma coisa: o CBR, a média dos residentes na prova; a SBA, a posição do centro no relatório do ano; a SBCT e a ABORL-CCF, uma avaliação própria. Nunca junte nem compare as escalas.
- As escalas do CBR e da SBA são relativas. Na SBA, sempre haverá cerca de um quarto dos centros embaixo; o CBR só diz que são quatro grupos em ordem decrescente. "D" ou "1º quartil" não quer dizer reprovado.
- Sem classificação não é nota ruim. "Credenciado" não é nota.
- Não cruze a classificação com a nota de corte para dizer que uma causa a outra.
