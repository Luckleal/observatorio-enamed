// Fato à parte: programas de residência médica com bolsa do Ministério da Saúde, 2026.
// Não liga aos cursos: estar na mesma cidade não prova vínculo entre a faculdade e o programa.
let
    Fonte = Csv.Document(File.Contents(PastaProjeto & "dados\residencias_2026.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Cabecalho, {
        {"nu_cnpj", type text}, {"no_instituicao", type text}, {"no_municipio", type text}, {"sg_uf", type text},
        {"tp_programa", type text}, {"no_programa", type text}, {"qt_anos", Int64.Type}, {"qt_residentes", Int64.Type}
    }, "en-US"),
    Nomes = Table.TransformColumns(Tipos, {{"no_instituicao", fnNomeProprio, type text}}),
    Municipio = Table.AddColumn(Nomes, "municipio_uf", each [no_municipio] & "/" & [sg_uf], type text)
in
    Municipio
