// Dimensão: cada sociedade médica pesquisada, com o que publica e como ler. Inclui as que não publicam lista.
let
    Fonte = Csv.Document(File.Contents(PastaProjeto & "dados\sociedades.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Cabecalho, {
        {"sociedade", type text}, {"especialidades", type text}, {"resultado", type text}, {"como_ler", type text}, {"site", type text}, {"qt_servicos", Int64.Type}
    }, "en-US")
in
    Tipos
