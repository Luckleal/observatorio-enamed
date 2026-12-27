// Fato à parte: serviços nas listas das sociedades médicas. Escalas diferentes: nunca some, tire média nem compare entre sociedades.
let
    Fonte = Csv.Document(File.Contents(PastaProjeto & "dados\classificacao_sociedades.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Cabecalho, {
        {"sociedade", type text}, {"especialidade", type text}, {"servico", type text}, {"cidade", type text}, {"uf", type text}, {"classificacao", type text}, {"tipo", type text}, {"vigencia", type text}, {"url", type text}
    }, "en-US")
in
    Tipos
