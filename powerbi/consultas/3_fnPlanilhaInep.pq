// Função: limpa uma planilha oficial de conceito do Inep. Serve para 2025 e 2026, que têm as mesmas 20 colunas.
(arquivo as text) as table =>
let
    Fonte = Excel.Workbook(File.Contents(PastaProjeto & "dados\" & arquivo), false, true),
    // A primeira aba traz os cursos; a segunda, o histórico de atualizações.
    Aba = Table.SelectRows(Fonte, each [Kind] = "Sheet"){0}[Data],
    Cabecalho = Table.PromoteHeaders(Aba, [PromoteAllScalars = true]),
    // Os títulos do Inep têm espaços duplos e notas (¹ ²). Renomear pela posição evita erro de digitação.
    NomesNovos = {"ano", "co_area_avaliacao", "no_area_avaliacao", "grau", "co_ies", "no_ies", "sg_ies",
        "no_organizacao", "no_categoria", "co_curso", "co_modalidade", "co_municipio", "no_municipio", "sg_uf",
        "qt_inscritos", "qt_participantes", "qt_proficientes", "pc_oficial", "conceito", "cebas"},
    Renomeada = Table.RenameColumns(Cabecalho, List.Zip({Table.ColumnNames(Cabecalho), NomesNovos})),
    // As últimas linhas da planilha são notas de rodapé, sem código de curso.
    SemRodape = Table.SelectRows(Renomeada, each [co_curso] <> null),
    // "SC" é "sem conceito": vira vazio, nunca zero.
    SemSC = Table.ReplaceValue(SemRodape, "SC", null, Replacer.ReplaceValue, {"conceito"}),
    Tipos = Table.TransformColumnTypes(SemSC, {
        {"ano", Int64.Type}, {"co_ies", Int64.Type}, {"co_curso", Int64.Type}, {"co_municipio", Int64.Type},
        {"qt_inscritos", Int64.Type}, {"qt_participantes", Int64.Type}, {"qt_proficientes", Int64.Type},
        {"pc_oficial", type number}, {"conceito", Int64.Type}, {"no_ies", type text}, {"sg_ies", type text},
        {"no_organizacao", type text}, {"no_categoria", type text}, {"no_municipio", type text}, {"sg_uf", type text}
    }),
    NomeLimpo = Table.TransformColumns(Tipos, {{"no_ies", fnNomeProprio, type text}, {"sg_ies", Text.Trim, type text}}),
    // O primeiro dígito do código do município (IBGE) indica a região.
    Regiao = Table.AddColumn(NomeLimpo, "no_regiao", each
        {"Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste"}{Number.IntegerDivide([co_municipio], 1000000) - 1}, type text),
    // Agrupamento em rede é escolha do projeto, não do Inep.
    Rede = Table.AddColumn(Regiao, "tp_rede", each
        if Text.StartsWith([no_categoria], "Pública") then "Pública"
        else if [no_categoria] = "Especial" then "Especial"
        else "Privada", type text),
    Colunas = Table.SelectColumns(Rede, {"ano", "co_curso", "no_ies", "sg_ies", "no_municipio", "sg_uf", "no_regiao",
        "no_categoria", "tp_rede", "no_organizacao", "qt_inscritos", "qt_participantes", "qt_proficientes", "conceito"})
in
    Colunas
