// Dimensão: cada hospital ou instituição do Enare, em 2025/2026 e 2026/2027. A chave é o nome com a cidade.
let
    Fonte = Csv.Document(File.Contents(PastaProjeto & "dados\hospitais_enare.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Cabecalho, {
        {"hospital_local", type text}, {"hospital", type text}, {"municipio_uf", type text}, {"sg_uf", type text}, {"edicoes", type text}
    }, "en-US")
in
    Tipos
