// Fato: uma linha por curso e área, só 2026. É estimativa do projeto; 39 cursos ficam de fora.
let
    Fonte = Csv.Document(File.Contents(PastaProjeto & "dados\areas_2026.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Cabecalho, {
        {"co_curso", Int64.Type}, {"nr_area", Int64.Type}, {"no_area", type text}, {"qt_provas", Int64.Type},
        {"pc", type number}, {"pc_brasil", type number}, {"ic_inf", type number}, {"ic_sup", type number},
        {"leitura", type text}, {"nivel_area", type text}
    }, "en-US")
in
    Tipos
