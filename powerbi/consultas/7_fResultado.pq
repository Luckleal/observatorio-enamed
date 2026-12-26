// Fato: uma linha por curso e ano.
let
    Colunas = {"ano", "co_curso", "qt_inscritos", "qt_participantes", "qt_proficientes", "conceito"},
    Todos = Table.Combine({Table.SelectColumns(Planilha2026, Colunas), Table.SelectColumns(Planilha2025, Colunas)}),
    // Resultado que o Inep não publicou fica vazio. O projeto não calcula um valor no lugar.
    Situacao = Table.AddColumn(Todos, "situacao", each
        if [qt_proficientes] = null then "Não publicado" else "Oficial", type text),
    Tipos = Table.TransformColumnTypes(Situacao, {{"conceito", Int64.Type}})
in
    Tipos
