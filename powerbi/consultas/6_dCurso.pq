// Dimensão: uma linha por curso. Vale o cadastro de 2026; 2025 só completa os cursos que não aparecem em 2026.
let
    Cadastro = {"co_curso", "no_ies", "sg_ies", "no_municipio", "sg_uf", "no_regiao", "no_categoria", "tp_rede", "no_organizacao"},
    De2026 = Table.SelectColumns(Planilha2026, Cadastro),
    So2025 = Table.NestedJoin(Planilha2025, {"co_curso"}, De2026, {"co_curso"}, "x", JoinKind.LeftAnti),
    De2025 = Table.SelectColumns(So2025, Cadastro),
    Todos = Table.Combine({De2026, De2025}),
    // A planilha de 2026 perdeu acentos em muitos nomes. Quando só o acento muda, vale a grafia de 2025.
    SemAcento = (t) => List.Accumulate(List.Zip({Text.ToList("áàâãéêíóôõúüç"), Text.ToList("aaaaeeiooouuc")}), Text.Lower(t), (s, p) => Text.Replace(s, p{0}, p{1})),
    Nomes2025 = Table.RenameColumns(Table.SelectColumns(Planilha2025, {"co_curso", "no_ies"}), {{"co_curso", "c25"}, {"no_ies", "n25"}}),
    ComNome = Table.Join(Todos, "co_curso", Nomes2025, "c25", JoinKind.LeftOuter),
    Acentuado = Table.RemoveColumns(Table.RenameColumns(Table.RemoveColumns(Table.AddColumn(ComNome, "nome", each
        if [n25] <> null and [no_ies] <> null and SemAcento([n25]) = SemAcento([no_ies]) then [n25] else [no_ies], type text), {"no_ies"}), {{"nome", "no_ies"}}), {"c25", "n25"}),
    SemTraco = Table.ReplaceValue(Acentuado, "-", null, Replacer.ReplaceValue, {"sg_ies"}),
    // Nome curto para colunas estreitas: sigla (ou começo do nome) e código, que nunca se repete.
    Curto = Table.AddColumn(SemTraco, "curso_curto", each
        (if [sg_ies] <> null and Text.Length([sg_ies]) <= 24 then [sg_ies] else Text.Start([no_ies], 24)) & " · " & Text.From([co_curso]), type text),
    Rotulo = Table.AddColumn(Curto, "curso", each
        [no_ies] & (if [sg_ies] = null then "" else " (" & [sg_ies] & ")")
            & ", " & [no_municipio] & "/" & [sg_uf] & ", código " & Text.From([co_curso]), type text),
    // Posição da sede do município (IBGE), não o endereço do curso. Só existe para os cursos de 2026.
    Coordenadas = Table.TransformColumnTypes(
        Table.PromoteHeaders(Csv.Document(File.Contents(PastaProjeto & "dados\coordenadas.csv"),
            [Delimiter = ",", Encoding = 65001]), [PromoteAllScalars = true]),
        {{"co_curso", Int64.Type}, {"latitude", type number}, {"longitude", type number}}, "en-US"),
    Junta = Table.NestedJoin(Rotulo, {"co_curso"}, Coordenadas, {"co_curso"}, "geo", JoinKind.LeftOuter),
    ComPosicao = Table.ExpandTableColumn(Junta, "geo", {"latitude", "longitude"}),
    Municipio = Table.AddColumn(ComPosicao, "municipio_uf", each [no_municipio] & "/" & [sg_uf], type text),
    // O conceito em texto fica aqui para servir de filtro nas listas de cursos.
    Notas2026 = Table.SelectColumns(Planilha2026, {"co_curso", "conceito"}),
    JuntaNota = Table.NestedJoin(Municipio, {"co_curso"}, Notas2026, {"co_curso"}, "nota", JoinKind.LeftOuter),
    Conceito = Table.AddColumn(JuntaNota, "conceito_2026", each
        if Table.IsEmpty([nota]) then "Só em 2025"
        else if [nota]{0}[conceito] = null then "Sem conceito"
        else "Conceito " & Text.From([nota]{0}[conceito]), type text),
    SemNota = Table.RemoveColumns(Conceito, {"nota"}),
    Tipos = Table.TransformColumnTypes(SemNota, {{"co_curso", Int64.Type}, {"no_ies", type text}, {"sg_ies", type text},
        {"no_municipio", type text}, {"sg_uf", type text}, {"no_regiao", type text}, {"no_categoria", type text},
        {"tp_rede", type text}, {"no_organizacao", type text}, {"latitude", type number}, {"longitude", type number}})
in
    Tipos
