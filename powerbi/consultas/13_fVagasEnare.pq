// Fato: vagas de residência médica do Enare 2026/2027, por programa. Esta edição ainda não tem nota de corte.
let
    Fonte = Csv.Document(File.Contents(PastaProjeto & "dados\vagas_enare_2026.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Cabecalho, {
        {"id", Int64.Type}, {"edicao", type text}, {"sg_uf", type text}, {"municipio", type text}, {"municipio_uf", type text}, {"hospital", type text},
        {"hospital_local", type text}, {"instituicao", type text}, {"cenario", type text}, {"especialidade", type text}, {"tipo", type text}, {"qt_vagas", Int64.Type}
    }, "en-US")
in
    Tipos
