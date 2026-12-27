# Montar o painel no Power BI

Você vai refazer o tratamento em Power Query, ligar as tabelas, criar medidas em DAX e entender as nove páginas.
Os nomes dos menus podem variar um pouco conforme a versão.

## Atalho: modelo pronto
As etapas 2 a 4 já estão feitas em `C:\Observatorio\modelo\observatorio.pbip` (conferido em 26/12/2026: 49 de 49 testes OK).
As nove páginas também já estão montadas (etapa 5).
Se as tabelas abrirem vazias, clique em **Atualizar agora**.

## 1. Preparar
1. Instale o **Power BI Desktop** pela Microsoft Store (gratuito, só para Windows).
2. Coloque a pasta `powerbi` em `C:\Observatorio\`. Deve existir o arquivo `C:\Observatorio\powerbi\ROTEIRO.md`.
3. Abra o Power BI com um relatório em branco e salve como `observatorio.pbix`.

## 2. Tratar os dados (Power Query)
1. **Página Inicial > Transformar dados**.
2. Para cada arquivo de `consultas`, **na ordem do número**:
   - **Nova Fonte > Consulta Nula**, depois **Editor Avançado**.
   - Apague o que estiver lá, cole o conteúdo do arquivo e conclua.
   - Renomeie a consulta com o nome do arquivo, **sem o número e sem `.pq`**: `PastaProjeto`, `fnNomeProprio`, `fnPlanilhaInep`, `Planilha2026`, `Planilha2025`, `dCurso`, `fResultado`, `fArea`, `dArea`, `fResidencia`, `dHospital`, `fNotaResidencia`, `fVagasEnare`, `dEspecialidade`, `dSociedade`, `fSociedade`.
3. Se a pasta estiver em outro lugar, mude o valor de `PastaProjeto` e mantenha a barra no final.
4. Em `Planilha2026` e `Planilha2025`, clique com o botão direito e desmarque **Habilitar carga**. Elas só alimentam as outras.
5. **Fechar e Aplicar**. Se perguntar sobre privacidade, use **Organizacional** para os arquivos.

**Para aprender:** clique em cada etapa de `Planilha2026`, à direita, e veja a tabela mudar.

| Problema na planilha do Inep | Etapa que resolve |
|---|---|
| Títulos com espaços duplos e notas ¹ ² | `Renomeada` |
| Notas de rodapé misturadas às linhas | `SemRodape` |
| "SC" no meio dos conceitos | `SemSC` |
| Nomes em maiúsculas | `NomeLimpo` |
| Falta a região | `Regiao` |

## 3. Ligar as tabelas
Na **Exibição de modelo**, apague as ligações automáticas e crie só estas oito, arrastando da primeira para a segunda:

| De (1) | Para (muitos) |
|---|---|
| `dCurso[co_curso]` | `fResultado[co_curso]` |
| `dCurso[co_curso]` | `fArea[co_curso]` |
| `dArea[nr_area]` | `fArea[nr_area]` |
| `dHospital[hospital_local]` | `fNotaResidencia[hospital_local]` |
| `dHospital[hospital_local]` | `fVagasEnare[hospital_local]` |
| `dEspecialidade[especialidade]` | `fNotaResidencia[especialidade]` |
| `dEspecialidade[especialidade]` | `fVagasEnare[especialidade]` |
| `dSociedade[sociedade]` | `fSociedade[sociedade]` |

As tabelas de residência não se ligam a `dCurso` de propósito: nada prova que um hospital forma os alunos de certa faculdade. `fResidencia` fica sem ligação.

Todas são **um para muitos**, com filtro em **direção única**. Isso se chama **modelo estrela**: `d` é dimensão (descreve) e `f` é fato (mede).

## 4. Criar as medidas (DAX)
1. **Página Inicial > Inserir dados**, dê o nome `_Medidas` e carregue.
2. Abra a **Exibição de consulta DAX**, apague o texto e cole `medidas.dax` inteiro.
3. Clique em **Executar**. As 49 linhas devem dizer **OK**. Se alguma disser **CONFERIR**, pare e me mostre.
4. Clique em **Atualizar modelo com alterações** para gravar as 62 medidas.
5. Formate como porcentagem, com 1 casa: `% proficientes`, `% proficientes Brasil`, `% proficientes do curso`, `Mediana dos cursos`, `Faixa mínima`, `Faixa máxima`, `% acertos`, `% acertos Brasil`, `Acertos do curso na área` e `Acertos do Brasil na área`. Nas medidas em pontos, use número decimal com 1 casa.

Se o Power BI reclamar das vírgulas, veja nas opções de DAX se o separador é o padrão (vírgula).

## 5. As páginas
Com o Power BI fechado, `bash scripts/aplicar_powerbi.sh` cria ou refaz o projeto em `C:\Observatorio\modelo\observatorio.pbip` (é ele que você abre, não o `.pbix` da etapa 1): consultas, medidas, tema e páginas. **Mudanças feitas à mão nas páginas se perdem.**

| Página | O que responde | Como usar |
|---|---|---|
| Brasil | Como foram os cursos em 2026? | Filtre por estado ou categoria |
| Faculdades | Quais são as notas desta faculdade? | Filtre ou busque, e clique em um nome |
| Mapa | Onde estão os cursos e quais as notas? | Clique em uma cidade, ou escolha no filtro, para ver as notas e as áreas das faculdades de lá |
| Meu curso | Como foi o curso em 2025 e 2026? | Escolha na lista |
| Áreas | Em quais áreas olhar primeiro? | Escolha na lista |
| Notas residência | Qual foi a nota de corte e a do último convocado da lista de espera? | Filtre por especialidade, instituição, estado, cidade ou tipo. O asterisco marca nota com bônus. Traz a classificação da sociedade. Só Enare 2025/2026 |
| Hospitais Enare | Qual foi a nota de corte e a do último convocado em cada hospital, e quantas vagas ele abriu agora? | Filtre por estado, cidade ou especialidade e clique em um hospital |
| Sociedades | O que cada sociedade médica publica sobre os serviços que formam especialistas? | Filtre por especialidade, sociedade, tipo ou estado |
| Residências | Onde há residência com bolsa federal? | Filtre por estado, cidade ou especialidade |

O curso escolhido em Faculdades deve acompanhar Meu curso e Áreas. Dentro do Power BI Desktop, use **Ctrl + clique** nos botões e na navegação do topo.

**Confira:**
- Brasil: 73,4%, 342 e 10. Medianas: Pública Estadual 90,2% e Pública Federal 86,1%.
- UFAM (código 389): conceito 3; 67,7%; faixa de 58,0% a 76,1%; Ginecologia e Obstetrícia "abaixo".
- Mapa: São Paulo/SP tem 12 cursos.
- Notas residência, sem filtro: 1.952 programas, 208 instituições, 7.420 vagas e 1.062 programas com nota do último convocado. Clínica Médica na Universidade Federal da Bahia: corte 860,00 e último convocado 750,00.
- Hospitais Enare, sem filtro: 394 hospitais e instituições (o mesmo nome em duas cidades conta duas vezes), 1.849 programas com nota e 8.295 vagas em 2026/2027. Hospital das Clínicas da UFMG, Dermatologia: 924,00.
- Sociedades, sem filtro: 2.421 registros, 420 com nota ou nível e 30 sociedades com lista. CBR, Radiologia, "Com nota ou nível": 180.
- Residências: 5.754 programas (4.694 com ao menos um bolsista), 891 instituições, 314 cidades e 35.513 residentes com bolsa.

## 6. Cuidados
- **Não faça ranking de cursos.** Quase todos têm faixa que alcança mais de um conceito.
- **O grupo avaliado mudou entre 2025 e 2026:** não apresente a diferença como melhora ou piora.
- **Três cursos não têm resultado de 2025 publicado**, dois deles por decisão judicial. O relatório mostra "Não publicado"; não calcule um valor no lugar.
- **Não publique ainda** (inclusive em "Publicar na Web"): falta confirmar a licença com o Inep.
- **A nota de corte é a da residência, só no Enare 2025/2026.** 2026/2027 ainda não tem nota. "Sem nota" não é zero, e a nota não mede a qualidade do hospital.
- **Bônus de 10%:** para residência em Medicina de Família e Comunidade ou Provab; a lista não separa os dois, e parte vem de decisão judicial provisória. O asterisco (*) marca a nota que já inclui o bônus. "Vagas" inclui cotas, mas não a reserva militar, que a fonte conta à parte; "aprovados" é só a ampla concorrência.
- **Último convocado** é a menor nota da ampla concorrência entre os chamados da lista de espera até 31/03/2026. O traço não diz o motivo, de propósito: em grupo de uma pessoa, ele a exporia. Convocado não é matriculado.
- **As escalas das sociedades não se comparam.** Um "A" do CBR não é um "A" da ABORL-CCF, e "credenciado" não é nota. Sem classificação não é nota ruim.
- **O nome do hospital muda entre as edições.** Sumir de uma lista não prova que ele saiu do Enare: pode estar com o nome da universidade ou da secretaria.
- **Residências não são todas as do país:** a base só tem programas com bolsa do Ministério da Saúde. Mesma cidade não prova vínculo com a faculdade.

## 7. Saiba explicar na entrevista
- **Por que `% proficientes` divide os totais em vez de fazer a média dos cursos?** Porque um curso com 30 alunos pesaria o mesmo que um com 300.
- **Por que "SC" vira vazio e não zero?** Porque o curso não foi avaliado; zero seria um resultado falso.
- **Por que tabelas `d` e `f`?** Cada informação fica em um só lugar, e um filtro vale para todos os gráficos.
- **O que faz `REMOVEFILTERS` em `% proficientes Brasil`?** Ignora o curso escolhido para mostrar sempre o país.
- **Por que a mediana filtra os cursos sem resultado?** `MEDIANX` conta vazio como zero. Sem o filtro, a Pública Estadual aparecia com 87,1% em vez de 90,2%.
- **Por que a medida trava em um ano?** Somar 2025 e 2026 misturaria grupos diferentes.
